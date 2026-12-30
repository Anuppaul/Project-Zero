"""Independent isolated Ethernet VM integration oracle (no external network)."""
import contextlib
import hashlib
import os
from pathlib import Path
import select
import socket
import statistics
import struct
import time

HERE=Path(__file__).resolve().parent
GUEST_MAC=bytes.fromhex('525400310901')
PEER_MAC=bytes.fromhex('525400310902')
GUEST_IP=bytes((192,0,2,1))
PEER_IP=bytes((192,0,2,2))
BROADCAST=bytes([255])*6
PORT=31309
DCTL=0x1a1000
RX=0x1a2000
TX=0x1a3000
SCTL=0x1a4000
AUDIT=0x1a5000
MASK=(1<<64)-1


def checksum(data):
    """Independent one's complement sum, network byte order."""
    if len(data)&1:data+=b'\0'
    total=sum(struct.unpack('!'+str(len(data)//2)+'H',data))
    while total>>16:total=(total&0xffff)+(total>>16)
    return (~total)&0xffff


def ethernet(dst,src,kind,payload,pad=True):
    assert len(dst)==len(src)==6
    raw=dst+src+struct.pack('!H',kind)+payload
    return raw.ljust(60,b'\0') if pad else raw


def arp_request(dst=BROADCAST,src=PEER_MAC,sha=None,spa=PEER_IP,tha=None,tpa=GUEST_IP,op=1):
    if sha is None:sha=src
    if tha is None:tha=bytes(6) if dst==BROADCAST else GUEST_MAC
    raw=struct.pack('!HHBBH',1,0x0800,6,4,op)+sha+spa+tha+tpa
    return ethernet(dst,src,0x0806,raw)


def udp_request(payload=b'',source=41000,dest=PORT,ident=0x3109,
                srcmac=PEER_MAC,dstmac=GUEST_MAC,srcip=PEER_IP,dstip=GUEST_IP,
                fragment=0,ttl=64,ip_checksum=True,udp_checksum=True,
                udp_len=None,total_len=None,ihl=5,protocol=17):
    """Construct test frames for the private VM socket only."""
    assert isinstance(payload,bytes) and len(payload)<=1400
    ulen=8+len(payload) if udp_len is None else udp_len
    udp=struct.pack('!4H',source,dest,ulen,0)+payload
    if udp_checksum:
        csum=checksum(srcip+dstip+struct.pack('!BBH',0,17,ulen)+udp) or 0xffff
        udp=udp[:6]+struct.pack('!H',csum)+udp[8:]
    tlen=20+len(udp) if total_len is None else total_len
    ip=struct.pack('!BBHHHBBH4s4s',0x40|ihl,0,tlen,ident,fragment,ttl,protocol,0,srcip,dstip)
    if ip_checksum:
        ip=ip[:10]+struct.pack('!H',checksum(ip))+ip[12:]
    return ethernet(dstmac,srcmac,0x0800,ip+udp)


def valid_arp(frame):
    assert len(frame)==60
    assert frame[:14]==PEER_MAC+GUEST_MAC+struct.pack('!H',0x0806)
    assert frame[14:42]==struct.pack('!HHBBH',1,0x0800,6,4,2)+GUEST_MAC+GUEST_IP+PEER_MAC+PEER_IP
    assert frame[42:]==bytes(18)


def parse_udp(frame,payload,source):
    assert len(frame)>=60
    assert frame[:14]==PEER_MAC+GUEST_MAC+struct.pack('!H',0x0800)
    ip=frame[14:34]
    ver,tos,total,ipid,flags,ttl,proto,ipcs,src,dst=struct.unpack('!BBHHHBBH4s4s',ip)
    assert (ver,tos,total,ipid,flags,ttl,proto)==(0x45,0,28+len(payload),0,0,64,17)
    assert src==GUEST_IP and dst==PEER_IP and checksum(ip)==0
    assert len(frame)==max(60,14+total)
    assert frame[14+total:]==bytes(len(frame)-14-total)
    udp=frame[34:14+total]
    sport,dport,ulen,ucs=struct.unpack_from('!4H',udp)
    assert (sport,dport,ulen)==(PORT,source,8+len(payload)) and ucs!=0
    assert checksum(src+dst+struct.pack('!BBH',0,17,ulen)+udp)==0
    assert udp[8:]==payload
    return (ipcs,ucs)


class Link:
    """QEMU socket netdev framing over a private AF_UNIX socketpair."""
    def __init__(self,sock):
        assert sock.family==socket.AF_UNIX and sock.type&socket.SOCK_STREAM
        self.sock=sock
    def send(self,frame):
        assert 14<=len(frame)<=1514
        self.sock.sendall(struct.pack('!I',len(frame))+frame)
    def read_exact(self,n,timeout):
        out=bytearray();end=time.monotonic()+timeout
        while len(out)<n:
            remain=end-time.monotonic()
            if remain<=0 or not select.select([self.sock],[],[],remain)[0]:
                raise TimeoutError(('Ethernet socket read',n,len(out)))
            x=self.sock.recv(n-len(out))
            if not x:raise EOFError('QEMU socket netdev closed')
            out.extend(x)
        return bytes(out)
    def receive(self,timeout=3):
        n=struct.unpack('!I',self.read_exact(4,timeout))[0]
        assert 14<=n<=1514,('QEMU frame length',n)
        return self.read_exact(n,timeout)
    def silent(self,timeout=.04):
        assert not select.select([self.sock],[],[],timeout)[0],('unexpected Ethernet frame',self.receive(.3).hex())
    def drain(self):
        seen=[]
        while select.select([self.sock],[],[],0)[0]:
            seen.append(self.receive(.5))
            assert len(seen)<=64
        return seen


def qword(raw,off=0):return struct.unpack_from('<Q',raw,off)[0]
def signed(x):return x-(1<<64) if x>>63 else x


def driver(g,p):
    raw=g.memory(p+DCTL,0x200)
    assert raw[:8]==b'PZNET001'
    names=('state','bar','cf8','mac','rx','rx_bytes','empty','rx_errors','tx','tx_bytes','tx_errors',
           'denied','polls','dma_reads','dma_writes','last_result','isr','last_rx_len','last_tx_len',
           'closes','wrap','boundary','current','header')
    vals=dict(zip(names,struct.unpack_from('<24Q',raw,8)))
    vals['last_result']=signed(vals['last_result'])
    vals['prom']=raw[0x100:0x120]
    return vals


def service(g,p):
    raw=g.memory(p+SCTL,0x100)
    assert raw[:8]==b'PZNETS01'
    names=('frames','arp','udp','denied','malformed','unsupported','checksum','length',
           'errors','sent','empty','last_frame','last_driver')
    vals=dict(zip(names,struct.unpack_from('<13Q',raw,8)))
    vals['last_frame']=signed(vals['last_frame'])
    vals['last_driver']=signed(vals['last_driver'])
    return vals


def wait_counter(g,p,off,expected,timeout=3):
    deadline=time.monotonic()+timeout
    while True:
        value=qword(g.memory(p+off,8))
        assert value<=expected,(off,value,expected)
        if value==expected:return
        if time.monotonic()>=deadline:raise TimeoutError(('guest counter',hex(off),value,expected))
        time.sleep(.001)


def serial_probe(v,g,p):
    pre=bytearray()
    while select.select([g.rx],[],[],0)[0]:pre.extend(os.read(g.rx,65536))
    assert pre.endswith(v.READY),pre[-100:]
    seq=acc=0
    for val in (0,1,255,42):
        assert os.write(g.tx,bytes([val]))==1
        if val:
            seq+=1;acc^=val;acc=(((acc<<7)|(acc>>57))+seq)&MASK
        assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))==(b'PZACK002',val,seq,acc)
    print('  exact four serial challenge ACKs continued')


def mutate(frame,off,val):
    out=bytearray(frame);out[off]=val
    return bytes(out)


def malformed_cases():
    base=udp_request(b'bad-data')
    badip=mutate(base,24,base[24]^1)
    badudp=mutate(base,40,base[40]^1)
    return [
        ('foreign Ethernet source',udp_request(b'x',srcmac=bytes.fromhex('525400310903')),'denied'),
        ('foreign IPv4 source',udp_request(b'x',srcip=bytes((192,0,2,3))),'denied'),
        ('foreign IPv4 destination',udp_request(b'x',dstip=bytes((192,0,2,4))),'denied'),
        ('broadcast UDP',udp_request(b'x',dstmac=BROADCAST),'denied'),
        ('ARP mismatched sender',arp_request(sha=bytes.fromhex('525400310903')),'denied'),
        ('ARP foreign target IP',arp_request(tpa=bytes((192,0,2,4))),'denied'),
        ('ARP wrong opcode',arp_request(op=2),'unsupported'),
        ('ARP wrong hardware length',mutate(arp_request(),18,5),'malformed'),
        ('unsupported EtherType',ethernet(GUEST_MAC,PEER_MAC,0x86dd,bytes(46)),'unsupported'),
        ('unsupported IPv4 protocol',udp_request(b'x',protocol=6),'unsupported'),
        ('bad IPv4 checksum',badip,'checksum'),
        ('bad UDP checksum',badudp,'checksum'),
        ('zero UDP checksum',udp_request(b'x',udp_checksum=False),'checksum'),
        ('IPv4 options',udp_request(b'x',ihl=6),'unsupported'),
        ('IPv4 MF',udp_request(b'x',fragment=0x2000),'unsupported'),
        ('IPv4 fragment offset',udp_request(b'x',fragment=1),'unsupported'),
        ('zero TTL',udp_request(b'x',ttl=0),'malformed'),
        ('wrong destination port',udp_request(b'x',dest=PORT-1),'denied'),
        ('zero source port',udp_request(b'x',source=0),'denied'),
        ('IP total too short',udp_request(b'x',total_len=19),'length'),
        ('IP total beyond frame',udp_request(b'x',total_len=100),'length'),
        ('UDP length mismatch',udp_request(b'x',udp_len=10),'length'),
        ('oversize UDP payload',udp_request(bytes(513)),'length'),
    ]


def run_online(v):
    with contextlib.closing(v.Guest(256,False,nic='ne2k')) as g:
        p,*_=v.ready(g);link=Link(g.net)
        assert not link.drain()
        initial_disk=g.disk.read_bytes()
        d=driver(g,p);s=service(g,p)
        assert d['state']==1 and d['mac']==int.from_bytes(GUEST_MAC,'little') and d['bar']>0 and d['cf8']&0x80000000,d
        assert d['dma_reads']==1 and not any(d[k] for k in ('rx','tx','rx_errors','tx_errors','dma_writes','wrap','closes')),d
        assert not any(s[k] for k in ('frames','arp','udp','denied','malformed','unsupported','checksum','length','errors','sent')),s
        print(f"PASS isolated NIC online BAR={d['bar']:#x} BDF-CF8={d['cf8']:#x} MAC={GUEST_MAC.hex(':')}")
        g.qmp('cont')
        counts={k:0 for k in ('arp','udp','denied','malformed','unsupported','checksum','length')}
        frames=sent=rx_bytes=tx_bytes=0
        digest=hashlib.sha256();times=[];last_reply=b''
        def tx(frame):
            nonlocal frames,rx_bytes
            frames+=1;rx_bytes+=len(frame);digest.update(frame);link.send(frame)
        def rx(category,t0):
            nonlocal sent,tx_bytes,last_reply
            result=link.receive(4);times.append((time.perf_counter_ns()-t0)/1e6)
            sent+=1;tx_bytes+=len(result);counts[category]+=1
            last_reply=result;digest.update(result);return result
        def arp(frame):
            t0=time.perf_counter_ns();tx(frame);valid_arp(rx('arp',t0))
        def udp(payload,source=41000,fragment=0,zero=False):
            frame=udp_request(payload,source=source,fragment=fragment)
            if zero:assert frame[40:42]==b'\xff\xff'
            t0=time.perf_counter_ns();tx(frame);reply=rx('udp',t0)
            _,ucs=parse_udp(reply,payload,source)
            if zero:assert ucs==0xffff
        arp(arp_request());arp(arp_request(dst=GUEST_MAC));arp(arp_request()[:42]+bytes(range(18)))
        udp(b'');udp(b'\x00\xff\x81\x12\x00');udp(bytes(range(256))*2,source=65535,fragment=0x4000)
        source=41000;plen=10
        neutral=checksum(PEER_IP+GUEST_IP+struct.pack('!BBH',0,17,plen)+struct.pack('!4H',source,PORT,plen,0)+bytes(2))
        udp(struct.pack('!H',neutral),source=source,zero=True)
        for i in range(144):
            n=(512,511,257,0,1,31,512,512)[i%8]
            payload=bytes((i*37+j*23)&255 for j in range(n))
            udp(payload,source=42000+i,fragment=0x4000 if i&1 else 0)
        for name,frame,category in malformed_cases():
            tx(frame);counts[category]+=1
            wait_counter(g,p,SCTL+8,frames)
            offset={'denied':32,'malformed':40,'unsupported':48,'checksum':56,'length':64}[category]
            wait_counter(g,p,SCTL+offset,counts[category]);link.silent(.04)
            expect={'denied':-13,'malformed':-22,'unsupported':-95,'checksum':-74,'length':-90}[category]
            s=service(g,p);assert s['last_frame']==expect,(name,s)
            assert g.memory(p+TX,4096)==bytes(4096),name
            print('  refusal',category,expect,name)
        udp(b'after all refusals',source=65535)
        wait_counter(g,p,SCTL+80,sent);link.silent(.03);g.qmp('stop')
        d=driver(g,p);s=service(g,p)
        assert d['state']==1 and (d['rx'],d['tx'],d['rx_bytes'],d['tx_bytes'])==(frames,sent,rx_bytes,tx_bytes),d
        assert not any(d[k] for k in ('rx_errors','tx_errors','denied','closes')),d
        assert d['dma_reads']==1+2*frames+d['wrap'] and d['dma_writes']==sent and d['wrap']>0,d
        assert d['last_tx_len']==len(last_reply),d
        assert d['empty']>0 and d['polls']>0
        assert (s['frames'],s['sent'],s['errors'],s['last_frame'])==(frames,sent,0,len(last_reply)),s
        for k,x in counts.items():assert s[k]==x,(k,s,x)
        assert s['empty']>0
        assert g.memory(p+TX,4096)==last_reply.ljust(4096,b'\0')
        assert g.memory(p+RX,4096)==bytes(4096)
        assert g.memory(p+AUDIT,4096)==bytes(4096)
        assert g.disk.read_bytes()==initial_disk
        print(f'PASS actual isolated Ethernet {frames} received / {sent} exact replies; {frames-sent} malformed/policy refusals')
        print(f'  RX {rx_bytes} B, TX {tx_bytes} B; remote DMA reads {d["dma_reads"]}, writes {d["dma_writes"]}, split ring reads {d["wrap"]}')
        print(f'  counters {counts}; SHA256 wire transcript {digest.hexdigest()}')
        ts=sorted(times);print(f'  QEMU/TCG host roundtrip samples {len(ts)}: median {statistics.median(ts):.3f} ms, p95 {ts[(len(ts)*95+99)//100-1]:.3f} ms, max {ts[-1]:.3f} ms')
        g.qmp('cont');serial_probe(v,g,p);link.silent(.04);g.qmp('stop')
        assert g.disk.read_bytes()==initial_disk
        print('PASS network isolation from mounted volume; no unexpected frames')


def run_degraded(v,nic):
    with contextlib.closing(v.Guest(256,False,nic=nic)) as g:
        p,*_=v.ready(g);initial_disk=g.disk.read_bytes()
        d=driver(g,p);s=service(g,p)
        expected={'absent':(0,-19),'ambiguous':(0,-17),'unsupported':(0,-19),'wrong_mac':(2,-22)}[nic]
        assert (d['state'],d['last_result'])==expected,(nic,d)
        assert not any(d[k] for k in ('mac','rx','rx_bytes','tx','tx_bytes','dma_writes','rx_errors','tx_errors','closes','wrap')),d
        if nic=='wrong_mac':
            assert d['bar']>0 and d['cf8'] and d['dma_reads']==1,d
            assert d['prom'][:12:2]==bytes.fromhex('525400310911'),d
        else:
            assert not any(d[k] for k in ('bar','cf8','dma_reads','polls')) and d['prom']==bytes(32),d
        assert not any(s.values()),s
        links=[Link(sock) for sock in g.nets]
        for link in links:assert not link.drain()
        g.qmp('cont')
        for link in links:
            link.send(arp_request());link.send(udp_request(b'degraded'));link.silent(.06)
        serial_probe(v,g,p);g.qmp('stop')
        assert driver(g,p)==d and service(g,p)==s,(nic,driver(g,p),service(g,p))
        assert g.memory(p+TX,4096)==g.memory(p+RX,4096)==g.memory(p+AUDIT,4096)==bytes(4096)
        assert g.disk.read_bytes()==initial_disk
        print(f'PASS {nic}: NIC state {expected[0]}, result {expected[1]}, no Ethernet replies or mutation; serial and mounted disk unaffected')


if __name__=='__main__':
    import argparse
    import vm_check as v
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--online-only',action='store_true')
    parser.add_argument('--degraded-only',action='store_true')
    args=parser.parse_args()
    assert not(args.online_only and args.degraded_only)
    v.initialize()
    if not args.degraded_only:run_online(v)
    if not args.online_only:
        for kind in ('absent','ambiguous','unsupported','wrong_mac'):run_degraded(v,kind)
    print('PASS isolated Ethernet VM integration suite')
