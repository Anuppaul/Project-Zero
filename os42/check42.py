"""One QEMU process. Only keyboard events cross the running build boundary."""
from audit42 import *
from check40 import T1,Oracle
import check41
check41.HERE=HERE
class Build(Screen):
    def wait(self,test,what,seconds=45):super().wait(test,what,seconds)
    def preview42(self,parent,l,app):
        start=time.monotonic()
        self.key('f5')
        duration=time.monotonic()-start
        self.stop()
        ctrl=self.g.memory(self.p+abi.B,160)
        ready,chosen,epoch,stage,size,gen,active=struct.unpack_from('<IIQ4I',ctrl)
        assert (ready,chosen,epoch,stage,active)==(1,app,self.u(CAT+8),8,(gen-1)%2),(ready,chosen,epoch,stage)
        slot=self.g.memory(self.p+abi.OUT,abi.BANK)
        assert struct.unpack_from('<I',slot,16)[0]==size
        assert ctrl[32:]==anchor42(parent)+digest(slot)+anchor42(slot)+digest(slot)
        successor(parent,slot,l,app,self.srv)
        print('PREVIEW ms',round(duration*1000,2),flush=True)
        self.start()
        return slot
    def refused(self,key='f6'):
        self.key(key)
        assert not self.u(abi.B) and not any(self.g.memory(self.p+abi.OUT,abi.BANK))
        assert self.g.memory(self.p+M+768,13)==b'Build refused'
    def publish(self):
        self.send('f6',True);time.sleep(.08);self.send('f6',False)
    def shortcut(self,idx):
        self.key('f8')
        self.wait(lambda:self.u(LIVE)==2 and not self.u(M+128) and m.hb(self.g,self.p,2)>=7,'F8')
        if idx<2:
            self.stop()
            t.live(self.g,self.p,2,self.ps[NAMES[idx]])
            self.start()
        else:self.app(2,T1,0)
        private(self,True)
        print('PASS F8 activated',NAMES[idx] if idx<2 else T1,flush=True)
def compare(path,old,slot,gen):
    data=(path/'release.img').read_bytes()
    pos=bank_offset(gen);end=pos+abi.BANK
    assert data[pos:end]==slot and data[:pos]==old[:pos] and data[end:]==old[end:]
    return data
def run(path,n):
    mod,ps=packages()
    with Service() as srv:
        raw,image,l=prepare(path,n,mod,ps,srv)
        old=(path/'release.img').read_bytes()
        parent=initial(image)
        assert bank(old,0)==parent
        with machine(path,n,raw) as g,patch.object(m,'stats',lambda g:counters(g,'work')):
            proc=g.proc.pid
            for gen in range(3):
                p,bounds=boot(g,path,gen)
                if gen:
                    print('RESET to live ms',round((time.monotonic()-start)*1000,2))
                    assert g.proc.pid==proc and g.proc.poll() is None
                    old=compare(path,old,slot,gen)
                    parent=slot
                stats=counters(g,'release')
                assert stats[0]==gen*abi.BANK and stats[2]>=gen and stats[3]==0,stats
                print('DISK primary writes, operations, flushes, errors',stats,flush=True)
                x=Build(g,p,bounds,ps,srv)
                if gen<2:x.setup(raw)
                else:x.oracle=expected;x.check()
                private(x)
                x.frame('gen%d'%gen)
                if gen==0:
                    x.key('f8');assert x.u(M+128)==1 and x.u(M+140)==2
                    x.refused()
                    if n==2:
                        x.preview42(parent,l,0x5600);x.key('f7')
                        assert not x.u(abi.B) and not any(g.memory(p+abi.OUT,abi.BANK))
                        x.refused()
                        x.preview42(parent,l,0x5600);x.key('down');x.refused();x.key('up')
                        print('PASS discard, blank preview, selection changed, preview invalidated')
                    x.key('down')
                    slot=x.preview42(parent,l,0x5601)
                elif gen==1:
                    x.shortcut(1)
                    x.grant(2);x.submit(2);x.result(check39.GOAL)
                    assert srv.peer.inbox==[check39.GOAL]
                    x.frame('goals')
                    x.menu()
                    if n==2:x.preview42(parent,l,0x5600)
                    x.select(0);x.apply(T1)
                    expected=x.oracle
                    x.menu()
                    if n==2:
                        x.refused()
                        print('PASS changed catalog invalidates preview')
                    x.key('down');x.key('down')
                    slot=x.preview42(parent,l,dist.TALLY)
                else:
                    x.shortcut(2);x.key('up',True);x.app(2,T1,1);x.frame('tally')
                    x.select(3,True);x.apply(('revoke',3));x.retired(2)
                    x.menu();x.key('f8')
                    assert x.u(M+128)==1 and not x.u(pool(2))
                    assert g.memory(p+M+768,16)==b'Build a shortcut'
                    print('PASS revoked shortcut cannot launch')
                    x.check();x.stop();break
                x.frame('preview%d'%(gen+1))
                assert counters(g,'release')==stats and (path/'release.img').read_bytes()==old
                start=time.monotonic()
                x.publish()
            serial=(path/'serial.log').read_bytes()
            assert [v[:1] for v in serial.split(b'PZREL:VERSION:')[1:]]==[b'1',b'2',b'1']
            assert b'PZREL:FAIL' not in serial
            assert counters(g,'release')==stats and (path/'release.img').read_bytes()==old
        state=str(path/'tpm')
        assert enroll(state)==anchor42(parent) and m.nv(state)==expected.digest()
        print('PASS R42',n,'vCPUs, one process, 0 -> 1 -> 2, A/B/A, both TPM indices, launcher and revocation')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():run(Path(td),int(sys.argv[1]))
