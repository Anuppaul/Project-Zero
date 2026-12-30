"""Independent packet reference versus actual host x86-64 native service.
Test-only driver stubs exercise service-step ABI; hardware driver acceptance
is performed by separate actual QEMU integration. No compiler/assembler.
"""
import ctypes as C,mmap,random,struct,sys,time,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes
import netservice
DCTL=0x1a1000;RX=0x1a2000;TX=0x1a3000;CTL=0x1a4000;STUB=0x1a5000
MASK=(1<<64)-1
GM=bytes.fromhex('525400310901');PM=bytes.fromhex('525400310902')
GI=bytes((192,0,2,1));PI=bytes((192,0,2,2));BC=bytes([255])*6
PORT=31309

def checksum(data):
    if len(data)&1:data+=b'\0'
    n=sum(struct.unpack(f'!{len(data)//2}H',data))
    while n>>16:n=(n&65535)+(n>>16)
    return n^65535

def udp_segment(payload,src,dst,srcip,dstip):
    u=struct.pack('!4H',src,dst,8+len(payload),0)+payload
    check=checksum(srcip+dstip+struct.pack('!BBH',0,17,len(u))+u) or 65535
    return u[:6]+struct.pack('!H',check)+u[8:]

def ip_packet(payload,src=12345,dst=PORT,srcip=PI,dstip=GI,ttl=50,flags=0,ident=123,tos=0):
    u=udp_segment(payload,src,dst,srcip,dstip)
    ip=struct.pack('!BBHHHBBH4s4s',0x45,tos,20+len(u),ident,flags,ttl,17,0,srcip,dstip)
    return ip[:10]+struct.pack('!H',checksum(ip))+ip[12:]+u

def arp_request(dst=BC,target=bytes(6)):
    return dst+PM+b'\x08\x06'+struct.pack('!HHBBH',1,0x800,6,4,1)+PM+PI+target+GI

def udp_request(payload,**kw):
    return GM+PM+b'\x08\x00'+ip_packet(payload,**kw)

def expected(packet,n):
    if not 14<=n<=1514:return -90,b''
    p=packet[:n];typ=p[12:14]
    if typ not in (b'\x08\x06',b'\x08\x00'):return -95,b''
    if p[6:12]!=PM:return -13,b''
    if typ==b'\x08\x06':
        if p[:6] not in (GM,BC):return -13,b''
        if not 42<=n<=60:return -90,b''
        if p[14:20]!=struct.pack('!HHBB',1,0x800,6,4):return -22,b''
        if p[20:22]!=b'\x00\x01':return -95,b''
        if p[22:32]!=PM+PI or p[38:42]!=GI or p[32:38] not in (bytes(6),GM):return -13,b''
        out=PM+GM+typ+struct.pack('!HHBBH',1,0x800,6,4,2)+GM+GI+PM+PI
        return 60,out.ljust(60,b'\0')
    if p[:6]!=GM:return -13,b''
    if n<42:return -90,b''
    if p[14]!=0x45:return -95,b''
    if p[22]==0:return -22,b''
    if p[23]!=17 or struct.unpack_from('!H',p,20)[0]&~0x4000:return -95,b''
    if p[26:34]!=PI+GI:return -13,b''
    total=struct.unpack_from('!H',p,16)[0]
    logical=total+14
    if not 28<=total<=540 or not logical<=n<=max(logical,60):return -90,b''
    if checksum(p[14:34]):return -74,b''
    src,dst,ulen,uc=struct.unpack_from('!4H',p,34)
    if ulen!=total-20:return -90,b''
    if src==0 or dst!=PORT:return -13,b''
    if uc==0 or checksum(PI+GI+struct.pack('!BBH',0,17,ulen)+p[34:logical]):return -74,b''
    out=PM+GM+typ+ip_packet(p[42:logical],src=PORT,dst=src,srcip=GI,dstip=PI,ttl=64,flags=0,ident=0)
    out=out.ljust(60,b'\0')
    return len(out),out

class Native:
    def __init__(self):
        a=Bytes();netservice.emit(a)
        # Test-only literal driver stubs; no host callback in native path.
        def d(n):return struct.pack('<I',n).hex()
        a.l('net_rx');a.h('49ff87'+d(STUB+16)+' 498b87'+d(STUB)+' c3')
        a.l('net_tx');a.h('49ff87'+d(STUB+24)+' 498987'+d(STUB+32)+' 498b87'+d(STUB+8)+' c3')
        a.l('adapter');a.h('53 55 4154 4155 4156 4157 4883ec18')
        a.h('4989ff 4889f0 4889d3 48891c24 4c897c2408')
        stamps=[0x82f1456789abcde0+i for i in range(4)]
        for op,n in zip(('48bd','49bc','49bd','49be'),stamps):a.h(op+struct.pack('<Q',n).hex())
        a.h('41ffd0 483b1c24');a.r('0f85','abi_bad')
        a.h('4c3b7c2408');a.r('0f85','abi_bad')
        for cmp,n in zip(('4839d5','4939d4','4939d5','4939d6'),stamps):
            a.h('48ba'+struct.pack('<Q',n).hex()+cmp);a.r('0f85','abi_bad')
        a.r('e9','abi_done');a.l('abi_bad');a.h('48b8ffffffffffffff7f')
        a.l('abi_done');a.h('4883c418 415f 415e 415d 415c 5d 5b c3')
        code=a.finish();self.labels=a.labels
        self.m=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE)
        self.m.write(code);self.base=C.addressof(C.c_char.from_buffer(self.m))
        libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
        assert libc.mprotect(self.base,len(code),mmap.PROT_READ|mmap.PROT_EXEC)==0
        self.fn=C.CFUNCTYPE(C.c_int64,*([C.c_uint64]*5))(self.base+a.labels['adapter']-0x1000)
        self.mem=C.create_string_buffer(STUB+4096);self.p=C.addressof(self.mem);self.calls=0
    def put(self,o,b):C.memmove(self.p+o,bytes(b),len(b))
    def get(self,o,n):return C.string_at(self.p+o,n)
    def word(self,o,v):self.put(o,struct.pack('<Q',v&MASK))
    def count(self,o):return struct.unpack('<Q',self.get(o,8))[0]
    def call(self,name,n=0):
        self.calls+=1
        r=self.fn(self.p,n&MASK,0x13579ace,0,self.base+self.labels['svc_'+name]-0x1000)
        assert r!=0x7fffffffffffffff
        return r

def main():
    n=Native();rng=random.Random(0x505a4931)
    assert n.call('init')==0
    assert n.get(CTL,4096)==b'PZNETS01'+bytes(4088)
    assert n.call('init')==-22 and n.get(CTL,4096)==b'PZNETS01'+bytes(4088)
    counts={x:0 for x in range(8,112,8)};lat=[];total=0
    status_offsets={-13:32,-22:40,-95:48,-74:56,-90:64}
    def frame(pkt,length=None):
        nonlocal total
        if length is None:length=len(pkt)
        rx=pkt+rng.randbytes(4096-len(pkt))
        n.put(RX,rx);n.put(TX,bytes([0xa5])*4096)
        result,out=expected(rx,length)
        t=time.perf_counter_ns();ret=n.call('frame',length);delta=time.perf_counter_ns()-t
        assert ret==result,(ret,result,length,pkt.hex())
        assert n.get(RX,4096)==rx
        assert n.get(TX,4096)==out.ljust(4096,b'\0'),(ret,pkt.hex())
        counts[8]+=1;counts[96]=result&MASK
        if result<0:counts[status_offsets[result]]+=1
        elif pkt[12:14]==b'\x08\x06':counts[16]+=1
        else:counts[24]+=1;lat.append(delta)
        expect=b'PZNETS01'+struct.pack('<13Q',*[counts[i] for i in range(8,112,8)])+bytes(4096-112)
        assert n.get(CTL,4096)==expect
        total+=1
    for dst in (BC,GM):
        for target in (bytes(6),GM):
            p=arp_request(dst,target)
            for pad in (0,1,18):frame(p+rng.randbytes(pad))
    # All 513 possible UDP sizes, odd/even, min frame padding, DF and
    # nonzero identification/TOS are accepted but replies deterministic.
    for sz in range(513):
        p=udp_request(rng.randbytes(sz),src=1+sz*127,flags=0x4000 if sz&1 else 0,tos=sz&255)
        frame(p);frame(p.ljust(60,b'\x83'))
    # Deliberately construct UDP response whose computed checksum is zero;
    # the emitted wire checksum must be FFFF, not absent.
    zero_header=struct.pack('!4H',PORT,4444,10,0)+bytes(2)
    value=checksum(GI+PI+struct.pack('!BBH',0,17,10)+zero_header)
    p=udp_request(struct.pack('!H',value),src=4444);frame(p)
    assert n.get(TX+40,2)==b'\xff\xff'
    for p,length in ((b'',0),(b'\0'*14,-1),(b'A'*1515,1515),
                     (arp_request()[:13],13),(arp_request(),41),(arp_request(),61),
                     (udp_request(bytes(513)),555),(udp_request(b'a'),41)):
        frame(p,length)
    bases=[arp_request(),arp_request(GM,GM),udp_request(b'abc'),udp_request(bytes(32)),udp_request(bytes(512))]
    for _ in range(10000):
        p=bytearray(rng.choice(bases))
        for j in range(rng.randint(1,6)):p[rng.randrange(len(p))]=rng.randrange(256)
        length=len(p) if rng.random()<.85 else rng.choice([0,13,14,41,42,60,61,554,555,1514,1515,-1])
        frame(bytes(p),length)
    assert all(counts[i]>0 for i in (16,24,32,40,48,56,64))
    print(f'PASS {total} actual native Ethernet/ARP/IPv4/UDP calls incl all payload sizes0..512, odd/even checksums, generated-zero checksum FFFF and 10,000 randomized malformed inputs')
    print('  exact reply bytes, unchanged RX, full zero TX on refusal, exact saturated-capable counters:',counts)
    # Saturation: no wrap on adversarial long-lived service.
    n.word(CTL+8,MASK);n.word(CTL+64,MASK);assert n.call('frame',-1)==-90
    assert n.count(CTL+8)==n.count(CTL+64)==MASK
    # Step dispatch with controlled native driver stubs, not hardware proof.
    n.put(CTL,bytes(4096));assert n.call('init')==0
    n.word(STUB,-11);n.word(DCTL+8,0)
    assert n.call('step')==0 and n.count(STUB+16)==0
    n.word(DCTL+8,1)
    assert n.call('step')==0 and n.count(CTL+88)==1 and n.count(STUB+16)==1
    n.word(STUB,-5)
    assert n.call('step')==0 and n.count(CTL+72)==1
    n.put(RX,b'\0'*60);n.word(STUB,60)
    assert n.call('step')==0 and n.count(CTL+48)==1 and n.count(STUB+24)==0
    p=arp_request();n.put(RX,p);n.word(STUB,len(p));n.word(STUB+8,0)
    assert n.call('step')==0 and n.count(CTL+16)==1 and n.count(CTL+80)==1 and n.count(STUB+32)==60
    n.word(STUB+8,-5)
    assert n.call('step')==0 and n.count(CTL+16)==2 and n.count(CTL+80)==1 and n.count(CTL+72)==2
    assert n.count(CTL+104)==(-5&MASK)
    print(f'PASS native svc_step offline/idle/RX error/refusal/Tx success/Tx error and saturation using direct-byte driver fixture; nonvolatile ABI checked on {n.calls} native calls')
    print(f'Host native UDP frame median {statistics.median(lat):.0f} ns incl ctypes, parsing, checksum, full TX clear; not VM/network latency')

if __name__=='__main__':main()
