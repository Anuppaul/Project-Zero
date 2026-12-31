"""Black-box inputs and read-only QMP observations of the network desktop."""
from lab39 import *
import statistics
from registry_abi import CAP
HERE=Path(__file__).resolve().parent
GOAL='কর্ম তালিকা'.encode()

def checksum(data):
    data+=bytes(len(data)%2)
    x=sum(struct.unpack('!%dH'%(len(data)//2),data))
    while x>>16:x=(x>>16)+(x&65535)
    return x^65535
def decode(frame):
    assert len(frame)>=60 and frame[12:14]==b'\x08\0'
    ip=frame[14:34]
    assert ip[0]==69 and ip[9]==17 and checksum(ip)==0
    n=int.from_bytes(ip[2:4],'big')
    assert len(frame)==14+n
    udp=frame[34:]
    src,dst,size,s=struct.unpack('!4H',udp[:8])
    assert size==len(udp) and s and checksum(ip[12:]+b'\0\x11'+udp[4:6]+udp)==0
    return src,dst,udp[8:]
def capture(path,server):
    raw=(path/'wire.pcap').read_bytes()
    assert raw[:4]==bytes.fromhex('d4c3b2a1')
    f=raw[24:];frames=0;apps=[];hellos=[]
    while f:
        n,actual=struct.unpack_from('<II',f,8)
        assert n==actual and n<=1514
        packet=f[16:16+n];f=f[16+n:]
        frames+=1
        if packet[12:14]==bytes.fromhex('0806'):continue
        src,dst,body=decode(packet)
        if dst==server.peer.addr[1]:
            if body[:3]==bytes.fromhex('17fefd'):apps.append(body)
            if body[:3]==bytes.fromhex('16fefd') and body[13]==1:hellos.append(body[27:59])
    assert len(hellos)==len(set(hellos))>=3
    assert len(apps)==len(set(apps))>=7
    assert GOAL not in raw and server.key not in raw and b'ack39' not in raw
    print('PASS independent PCAP',frames,'frames',len(hellos),'unique ClientHello randoms',len(apps),'distinct client ciphertexts, no test text or PSK',t.sha(raw))

class Trial:
    def __init__(self,g,p,bounds,ps,srv):
        self.g,self.p,self.bounds,self.ps,self.srv=g,p,bounds,ps,srv
        self.active=False
        self.times=[]
        self.snapshots=[]
        assert self.u(0x1a1008)==1
        self.start()
    def u(self,off):return struct.unpack('<I',self.g.memory(self.p+off,4))[0]
    def stat(self,off):return self.u(NET+off)
    def start(self):
        if not self.active:self.g.qmp('cont');self.active=True
    def stop(self):
        if self.active:v.pause_poll(self.g,self.p,self.bounds);self.active=False
    def wait(self,test,what,seconds=14):
        self.start()
        end=time.monotonic()+seconds
        while time.monotonic()<end:
            if self.srv.exc:raise self.srv.exc
            if test():return
            time.sleep(.025)
        raise AssertionError((what,struct.unpack('<32I',self.g.memory(self.p+NET,128)),self.g.memory(self.p+M+768,32),self.u(M+184),self.u(LIVE),self.u(M+128),[b.row(self.g,self.p,i)[:9] for i in (1,2,3)]))
    def key(self,k,app=False):
        off=STATE+64 if app else M+192
        if app:self.wait(lambda:not self.u(w.Q+8) and not self.u(M+128),'client focus '+k)
        old=self.u(off)
        polls=self.stat(112)
        self.start()
        for down in [True,False]:
            self.g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}])
            if down:time.sleep(.065)
        self.wait(lambda:self.u(off)>old,'key '+k)
        # Key consumption precedes the manager's display and focus commit.
        # Wait for the manager to return to its event loop after the syscall.
        beat=self.u(M+64)
        self.wait(lambda:self.stat(112)>=polls+10 and self.u(M+64)>=beat+3 and
                  not self.u(w.Q) and not self.u(M+0x98) and self.u(w.Q+8)==int(bool(self.u(M+128))) and
                  not self.u(LIVE+24),'publish '+k)
    def page(self,slot):
        return m.arena(self.g,self.p)[slot*32+4]&0xfffff000
    def snapshot(self,name):
        self.wait(lambda:not self.u(STATE) and not self.u(LIVE+24),'VGA commit')
        self.stop()
        frame=self.g.base/'frame.ppm'
        self.g.qmp('screendump',filename=str(frame))
        with Image.open(frame) as im:
            assert im.size==(640,480)
            data=im.convert('RGB').tobytes()
            if '--artifacts' in sys.argv:im.save(HERE/(name+'.png'))
        self.snapshots.append(t.sha(data))
        print('VGA',name,self.snapshots[-1])
        self.start()
    def launch(self,slot=2,idx=0):
        if self.u(M+128)!=1:self.key('f1')
        for _ in range(idx):self.key('down')
        self.key('ret')
        self.wait(lambda:self.u(LIVE)==slot and not self.u(M+128) and m.hb(self.g,self.p,slot)>=7,'mount '+str(slot))
        self.stop()
        t.live(self.g,self.p,slot,self.ps[NAMES[idx]])
        self.start()
    def grant(self,slot,allowed=True):
        self.key('f1')
        off=36 if allowed else 32
        start=self.stat(off)
        self.key('f2')
        self.wait(lambda:self.stat(off)>start,'permission')
        if allowed:
            assert self.stat(8)==slot and self.stat(16)==b.row(self.g,self.p,slot)[0]
        self.key('esc')
    def submit(self,slot=3):
        self.begin=time.monotonic()
        self.client=self.page(slot)
        self.count=b.q(self.g,self.client,0xb10)
        self.key('f6',True)
    def status(self):return struct.unpack('<q',self.g.memory(self.client+0xb00,8))[0]
    def result(self,want):
        c=self.client
        if isinstance(want,int):
            self.wait(lambda:self.status()==want and not b.q(self.g,c,0xb08),'error '+str(want))
            assert b.q(self.g,c,0xb10)==self.count
            return
        self.wait(lambda:b.q(self.g,c,0xb10)==self.count+1 and not b.q(self.g,c,0xb08),'response')
        assert self.status()==len(want)
        assert self.g.memory(c+0xc00,4+len(want))==struct.pack('<I',len(want))+want
        self.times.append((time.monotonic()-self.begin)*1000)
    def check_closed(self):
        self.wait(lambda:self.stat(8)==self.stat(4)==0,'revoke')
        self.stop()
        assert not any(self.g.memory(self.p+NET+128,0x3000-128))
        assert not any(self.g.memory(self.p+0x1a2000,8192))
        self.start()
    def reset(self):
        was=self.stat(72)
        self.key('f1');self.key('f3')
        self.wait(lambda:self.stat(72)==was+1 and self.u(0x1a1008)==1,'controller reset')
        self.key('esc')
    def isolation(self):
        self.stop()
        g,p=self.g,self.p
        with patch.object(b,'SIZE',net39.END):_,_,_,sections=b.pe()
        _,rva,_,off,_=sections['.text']
        image_base=p-sections['.data'][1]
        assert v.c.EFI.count(self.srv.key)==1
        secret=(image_base+rva+v.c.EFI.index(self.srv.key)-off)&~4095
        forbidden={secret,secret+4096,*range(p+NET,p+net39.LIMIT,4096),*range(p+0x1a1000,p+0x1a4000,4096)}
        count=0
        def walk(addr,level):
            nonlocal count
            assert addr not in forbidden
            for i,x in enumerate(t.qwords(g,addr,512)):
                if not x:continue
                if level==4 and not i:
                    assert x&7==3
                    continue
                assert x&5==5 and not x&128
                target=x&0xffffffffff000
                assert target not in forbidden
                if level>1:walk(target,level-1)
                else:count+=1
        for i in range(4):
            walk(p+0x375000+0x7000*i if i<2 else b.row(g,p,i)[13],4)
        print('PASS four active user address spaces,',count,'leaves exclude PSK, network workspace and NIC')
        self.start()
    def display(self):
        srv=self.srv
        self.snapshot('launcher')
        self.launch()
        self.grant(2,False);self.submit(2);self.result(-13)
        self.launch(3,1)
        self.submit();self.result(-13)
        assert self.stat(32)>=3 and not self.stat(8) and not self.u(0x1a1048)
        print('PASS signed Notes ineligible and eligible Goals initially denied, no packets')
        self.grant(3)
        self.submit();self.result(GOAL)
        assert srv.peer.inbox==[GOAL] and srv.peer.accepted==1 and self.stat(44)==1
        self.wait(lambda:self.g.memory(self.client+0x8a8,8)==b'Received','client caption')
        self.isolation()
        self.snapshot('connected')
        self.key('a',True)
        for _ in range(4):self.submit();self.result(GOAL+b'a')
        assert srv.peer.inbox==[GOAL]+[GOAL+b'a']*4 and self.stat(44)==1
        print('PASS DTLSv1.2 PSK-AES128-CCM',self.stat(52),'echoes, observed ms incl key hold',round(self.times[0],1),round(statistics.median(self.times[1:]),1))
        srv.peer.reply=b'ack39'
        self.key('f3',True)
        self.submit();self.result(b'ack39')
        srv.peer.reply=bytes(range(256))*2
        self.submit();self.result(srv.peer.reply)
        srv.peer.reply=False
        before=len(srv.peer.inbox)
        self.submit();self.result(-110)
        assert len(srv.peer.inbox)==before+1
        self.key('f3',True)
        srv.peer.reply=True
        print('PASS arbitrary authenticated reply, lost non-idempotent reply delivered once to peer, no automatic resend')
        self.submit();self.result(GOAL+b'a')
        self.reset()
        assert self.stat(4)==0 and self.stat(8)==3
        self.submit();self.result(GOAL+b'a')
        assert self.stat(44)==3
        # User-visible revocation while the client is blocked on a response.
        srv.peer.reply=False
        self.submit()
        self.wait(lambda:self.stat(4)==7,'waiting for response')
        self.key('f1');self.key('f2');self.result(-13)
        self.check_closed()
        srv.peer.reply=True
        self.key('esc')
        count=self.u(0x1a1048)
        self.submit();self.result(-13)
        assert self.u(0x1a1048)==count
        self.snapshot('revoked')
        print('PASS reset, in-flight withdrawal, full workspace wipe and subsequent denial')
        self.grant(3)
        self.key('f1');self.key('ret')
        self.wait(lambda:self.u(LIVE)==2,'focus Notes')
        self.submit(2);self.result(-13)
        assert self.stat(8)==3
        self.key('f1');self.key('down');self.key('ret')
        self.wait(lambda:self.u(LIVE)==3,'focus Goals')
        before=len(srv.peer.inbox)
        old=self.stat(60)
        self.g.qmp('set_link',name='pznet0',up=False)
        self.submit()
        self.key('b',True)
        self.wait(lambda:self.stat(60)>old,'loss detected')
        assert len(srv.peer.inbox)==before
        self.g.qmp('set_link',name='pznet0',up=True)
        self.result(GOAL+b'a')
        self.submit();self.result(GOAL+b'ab')
        assert srv.peer.inbox[before:]==[GOAL+b'a',GOAL+b'ab']
        print('PASS real QMP link down/up, isolated editing during loss, reconnect, retry count',self.stat(60))
        # Keep the peer offline for the full retry budget. Local text survives.
        srv.peer.blocked=True
        self.submit()
        self.result(-110)
        assert self.stat(88)==4 and not self.stat(4)
        srv.peer.blocked=False
        self.submit();self.result(GOAL+b'ab')
        print('PASS bounded offline termination, fresh user send, peer accepts',srv.peer.accepted)
        # Independent OpenSSL server has a different PSK for one connection.
        self.reset()
        before=len(srv.peer.inbox);prior=self.stat(44)
        srv.peer.key=os.urandom(16)
        count=len(srv.peer.identities)
        self.submit()
        self.wait(lambda:len(srv.peer.identities)>count,'PSK callback')
        self.wait(lambda:self.stat(4)==10,'unauthenticated peer expiry')
        assert len(srv.peer.inbox)==before and self.stat(44)==prior
        srv.peer.key=srv.key
        self.result(GOAL+b'ab')
        assert len(srv.peer.inbox)==before+1 and self.stat(44)==prior+1
        print('PASS wrong server key withheld data, recovered after peer correction')
        prev=self.stat(16)
        self.key('esc',True)
        self.check_closed()
        self.wait(lambda:self.u(LIVE)==2 and not self.u(w.pool(3)),'slot release')
        self.launch(3,1)
        assert b.row(self.g,self.p,3)[0]>prev
        self.submit();self.result(-13)
        print('PASS reclaimed slot 3 has no network authority, generation',prev,'to',b.row(self.g,self.p,3)[0])
        assert self.stat(52)==len(self.times) and self.stat(44)==srv.peer.accepted
        assert not self.u(STATE+72)
        print('PASS authenticated sessions, sent, delivered, dropped, retries, resets',*[self.stat(off) for off in (44,48,52,56,60,72)])
        self.stop()

def run(path,n,mod,ps,state,raw):
    nv=m.nv(state)
    with Service() as srv:
        (path/'nv.img').write_bytes(fixture38())
        with session39(path,n,mod,raw,state,srv.config,srv.key,devices='uans') as (g,p,bounds):
            trial=Trial(g,p,bounds,ps,srv)
            trial.display()
            assert trial.u(D+0x54)>0 and not trial.u(0x1990a8)
        capture(path,srv)
        assert m.nv(state)==nv and (path/'nv.img').read_bytes()==fixture38()
        print('PASS R39 desktop',n,'vCPUs, USB, TPM, disk and NVMe unchanged',t.sha(raw))

if __name__=='__main__':
    n=int(sys.argv[1])
    mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp)
        state,raw=install(path,n,mod,ps)
        run(path,n,mod,ps,state,raw)
