"""Real keyboard lifecycle tests and independent cold-boot verification."""
from audit40 import *
check39.HERE=HERE
T1,H,T2,T3,KEYS,T4=dist.FILES
class Trial(check39.Trial):
    def setup(self,raw):
        self.oracle=Oracle(raw)
        self.check()
    def check(self):
        self.stop()
        self.oracle.check(self.g,self.p)
        self.start()
    def info(self):return struct.unpack('<8I12s',self.g.memory(self.p+store.INFO,44))
    def rc(self):return struct.unpack('<i',self.g.memory(self.p+M+0xe8,4))[0]
    def menu(self):
        if self.u(M+128)!=1 or self.u(M+132):self.key('f1')
        assert self.u(M+128)==1 and self.u(M+132)==0
    def select(self,i,installed=False,rc=0):
        self.menu();self.key('f4')
        if installed:self.key('i')
        for _ in range(i-(3 if installed else 0)):self.key('down')
        assert self.u(M+128)==11 and self.u(M+224)==i and self.u(M+228)==int(installed)
        assert self.rc()==rc,(self.rc(),rc,self.info())
        if rc==0 and installed:
            ident,ver,rights,key,state,*_=self.oracle.row(i)
            mask=self.oracle.cat[536]
            if state==1 and mask>>(key-1)&1:state=4
            assert self.info()[:7]==(3,ident,ver,key,rights,state,ver),self.info()
        self.check()
    def preview(self,name):
        data=self.ps[name]
        if data[:8]==b'PZKEY004':
            epoch,count,mask=struct.unpack_from('<3Q',data,8)
            current=struct.unpack_from('<Q',self.oracle.cat,520)[0]
            assert self.info()[:7]==(2,0,epoch,count,mask,0,current),self.info()
        else:
            ident,rights,_,ver,key=struct.unpack_from('<5I',data,12)
            i=self.oracle.index(ident)
            row=self.oracle.row(i) if i is not None else [0]*8
            assert self.info()==(1,ident,ver,key,rights,row[4],row[1],0,data[65800:65812]),self.info()
    def apply(self,item,rc=0):
        if isinstance(item,tuple):
            self.key('delete' if item[0]=='remove' else 'r')
            assert self.u(M+236)==(13 if item[0]=='remove' else 12)
            self.check()
        else:self.preview(item)
        before=time.monotonic()
        self.key('ret')
        ms=(time.monotonic()-before)*1000
        assert self.rc()==rc,(item,self.rc(),rc,self.info())
        assert self.u(M+128)==(11 if rc else 1)
        if not rc:self.oracle.commit(item if isinstance(item,tuple) else self.ps[item])
        self.check()
        print('PASS',item,'rc',rc,'generation',self.oracle.gen,'Enter to redraw ms',round(ms,1),flush=True)
    def app(self,slot,name,value):
        self.wait(lambda:m.hb(self.g,self.p,slot)>=6 and not self.u(STATE) and not self.u(LIVE+24),'render')
        self.stop()
        gen=live(self.g,self.p,slot,self.ps[name],value)
        self.start()
        return gen
    def launch_app(self,idx,slot,name,value):
        self.menu()
        for _ in range(idx):self.key('down')
        self.key('ret')
        self.wait(lambda:self.u(LIVE)==slot and not self.u(M+128),'focus')
        return self.app(slot,name,value)
    def retired(self,i):
        self.wait(lambda:not self.u(pool(i)) and not self.u(LIVE+256*i),'retire')
        self.stop()
        assert not any(m.arena(self.g,self.p)[32*i:32*i+32])
        assert b.cap(self.g,self.p,i)[4]==0 and b.q(self.g,self.p,0x374000+i*256)==0
        self.start()
        print('PASS released window, capability, slot and all frames',i)
    def first(self):
        self.snapshot('launcher')
        self.select(0);self.key('v');self.preview(T1);self.snapshot('verify')
        self.apply(T1);self.select(1);self.apply(H)
        self.snapshot('installed')
        self.launch_app(3,2,H,20);self.key('up',True);self.app(2,H,21)
        self.launch_app(2,3,T1,0)
        self.key('up',True);self.app(3,T1,1)
        self.grant(3,False)
        assert self.stat(8)==0
        self.select(2);self.apply(T2,-13)
        self.select(3,True);self.apply(('remove',3),-13)
        self.key('esc');self.key('esc');self.key('esc',True);self.retired(3)
        self.select(2);self.apply(T2)
        self.select(0);self.apply(T1,-116)
        self.select(2);self.apply(T2,-116)
        self.menu();self.key('f10')
        for k in 'tall':self.key(k)
        assert self.u(M+140)==1
        self.key('ret')
        self.app(3,T2,0)
        self.key('up',True);self.key('up',True);self.key('down',True)
        self.app(3,T2,5);self.app(2,H,21)
        self.snapshot('running')
        self.key('f7',True);self.app(3,T2,0)
        self.select(3,True);self.key('r');self.key('esc');self.check()
        self.select(3,True);self.apply(('revoke',3));self.retired(3)
        self.app(2,H,21)
        self.select(3,True);self.snapshot('revoked')
        self.select(4,True);self.key('delete');self.key('up')
        assert not self.u(M+236)
        self.check()
        print('PASS concurrent independent publishers, search, active update and uninstall refusal, version change, cancellation, live local revocation')
    def offline(self):
        self.select(0,rc=-19)
        self.select(3,True)
        self.launch_app(2,2,H,20)
        self.key('down',True);self.app(2,H,19)
        self.select(3,True);self.apply(('remove',3))
        self.select(3,True)
        self.app(2,H,19)
        print('PASS persisted local revocation, removal, independent execution without distribution medium')
    def policy(self):
        self.select(2);self.apply(T2,-116)
        self.select(3);self.apply(T3)
        self.launch_app(2,2,T3,0);self.key('up',True);self.app(2,T3,10)
        self.select(4);self.snapshot('policy')
        self.apply(KEYS);self.retired(2)
        self.select(3,True)
        self.select(5,rc=-13)
        self.select(6);self.apply('restore-key',-13)
        self.select(3,True);self.apply(('remove',3))
        self.launch_app(2,2,H,20)
        self.key('esc',True);self.retired(2)
        self.select(4,True);self.apply(('remove',4))
        print('PASS persistent floor, v3 reinstatement, publisher withdrawal during execution, unrevocation and v4 rejected, both removed')
    def clean(self):
        self.select(0,rc=-13)
        self.select(3,True);self.select(4,True)
        self.menu()
        assert self.u(M+140)==2
        self.launch(2,1);self.grant(2);self.submit(2);self.result(check39.GOAL)
        assert self.srv.peer.inbox==[check39.GOAL]
        print('PASS cold tombstones, publisher exclusion and platform Goals DTLS echo')
    def invalid(self):
        for i,rc in enumerate((-74,-13,-74,-74,-74,-74,-74,-2)):
            self.key('f4' if i==0 else 'down')
            assert self.rc()==rc,(i,self.rc(),self.info())
            self.key('ret')
            assert self.rc()==rc and self.u(M+128)==11
            self.check()
        for _ in range(9):self.key('down')
        assert self.u(M+224)==15 and self.rc()==-2
        self.check()
        print('PASS changed signature, wrong publisher, invalid rights, entry, name, ID, changed policy, empty and upper bound')
    def damaged(self):
        self.select(4,True,-74)
        self.menu();self.key('down');self.key('down');self.key('ret')
        self.wait(lambda:not self.u(M+152) and self.u(M+128)==1,'refused launch')
        assert self.u(M+184)==0xffffffb6 and self.u(pool(2)+32)==1
        assert not self.u(LIVE+4) and not any(m.arena(self.g,self.p)[64:96])
        self.check()
        print('PASS changed installed code refused verification and execution')

def run(path,n,mod,ps,state,raw,steps):
    for name in steps:
        blobs=[ps[k] for k in (*dist.FILES,'restore-key')]
        if name=='invalid':
            def changed(name):
                data=bytearray(ps[name]);data[-256]^=1
                return bytes(data)
            blobs=[changed(T1),*[ps[k] for k in ('wrong-owner','wrong-rights','invalid-entry','invalid-name','invalid-manifest')],changed(KEYS)]
        if name=='damaged':
            original=raw
            raw=bytearray(raw);raw[Oracle(raw).offset(4)+256]^=1;raw=bytes(raw)
        medium40=dist.media(blobs)
        drive=path/'nv.img';drive.write_bytes(medium40)
        print('BOOT',name,n,'vCPUs',flush=True)
        with Service() as srv,session40(path,n,mod,raw,state,srv,name!='offline') as args:
            x=Trial(*args,ps,srv);x.setup(raw)
            getattr(x,name)()
            x.check();x.stop()
            raw=x.g.disk.read_bytes()
            assert x.u(D+0x54)>0 and not x.u(STATE+72)
        assert drive.read_bytes()==medium40
        assert m.nv(state)==x.oracle.digest()
        print('PASS cold receipt',name,'disk',t.sha(raw),'TPM',x.oracle.digest().hex(),'writes',x.oracle.writes,'flushes',x.oracle.flush,flush=True)
        if name=='damaged':raw=original
    return raw
if __name__=='__main__':
    n=int(sys.argv[1]);mod,ps=packages()
    with tempfile.TemporaryDirectory() as tmp,profile():
        path=Path(tmp)
        state,raw=install(path,n,mod,ps)
        run(path,n,mod,ps,state,raw,('invalid','first','damaged','offline','policy','clean'))
        print('PASS R40 lifecycle',n,'vCPUs')
