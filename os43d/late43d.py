"""Keep one dirty ATA FLUSH busy after a failed installation. Observe a new F5."""
import sys,struct,time,threading,tempfile,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os43c'))
from lab43c import fixture,lab,code
from retry43c import cached,cut

class Pending:
    def __init__(self,path):
        self.path=path
        self.blocked=threading.Event()
        self.commit=threading.Event()
        self.finished=threading.Event()
        self.abandon=False
    def write_bytes(self,data):
        assert not self.blocked.is_set()
        self.blocked.set()
        assert self.commit.wait(75)
        if self.abandon:raise ConnectionResetError
        count=self.path.write_bytes(data)
        self.finished.set()
        return count

def trial(path,old,role):
    mod,ps=lab.packages()
    with lab.Service() as srv:
        raw,img,l=lab.init(path,1,mod,ps,srv)
        bank=lab.initial(img)
        state=str(path/'tpm')
        disks=[path/'release.img',path/'rescue.img']
        seed=[p.read_bytes() for p in disks]
        pending=Pending(disks[role])
        with cached(path,raw) as (g,primary,mirror):
            try:
                x=lab.Build(g,*lab.boot(g,path,0),ps,srv)
                x.key('down')
                slot=x.preview42(bank,l,0x5601)
                pos=lab.bank_offset(1)
                updated=[s[:pos]+slot+s[pos+len(slot):] for s in seed]
                target=(primary,mirror)[role]
                target.file=pending
                x.refused('f6')
                assert pending.blocked.is_set() and not pending.finished.is_set()
                def diag():
                    return struct.unpack('<4sIQ7I',g.memory(x.p+code.DIAG,44))
                before=diag()
                print('PENDING',role,'before',before,'stage',x.u(lab.abi.B+16),flush=True)
                assert before[0:2]==(b'ATAC',role) and before[3]&128 and before[5]>=code.BUDGET
                assert before[7:]==(3,0xb008,0) and x.u(lab.abi.B+16)==9
                start=time.monotonic()
                x.refused('f5')
                elapsed=time.monotonic()-start
                after=diag()
                print('RETRY',role,'after',after,'seconds',round(elapsed,4),'stage',x.u(lab.abi.B+16),flush=True)
                assert not pending.finished.is_set() and x.u(lab.abi.B+16)==3
                assert target.stats()==(lab.abi.BANK,0,lab.abi.BANK)
                assert mirror.ram==updated[1] and primary.ram==(seed[0] if role else updated[0])
                if old:
                    assert after[2]!=before[2] and after[7]==3 and after[5]>=code.BUDGET
                    print('OBSERVED legacy replaced the timeout and polled the busy channel again',flush=True)
                else:
                    assert after==before[:-1]+(1,)
                    print('PASS preserved first timeout and refused busy retry',flush=True)
                pending.commit.set()
                assert pending.finished.wait(8)
                x.wait(lambda:target.stats()==(lab.abi.BANK,1,0),'persistence')
                assert x.preview42(bank,l,0x5601)==slot
                assert diag()[7:]==(0,0xb008,int(not old))
                cut(g)
            finally:
                pending.abandon=True
                pending.commit.set()
        assert [d.read_bytes() for d in disks]==[seed[0] if role else updated[0],updated[1]]
        assert lab.enroll(state)==lab.anchor42(bank) and lab.m.nv(state)==lab.Oracle(raw).digest()
        with lab.vm(path,1,raw) as g:
            x=lab.Build(g,*lab.boot(g,path,0),ps,srv)
            assert b'PZ43:REPAIR' not in lab.serial(path)
            assert x.u(code.DIAG+40)==0
            x.key('down')
            assert x.preview42(bank,l,0x5601)==slot
            x.publish()
            y=lab.Build(g,*lab.boot(g,path,1),ps,srv)
            y.shortcut(1)
            y.frame()
            y.stop()
        assert [d.read_bytes() for d in disks]==updated
        assert lab.enroll(state)==lab.anchor42(slot) and lab.m.nv(state)==lab.Oracle(raw).digest()
        print('PASS late flush',role,'unpublished after cut, explicit install once, both media and TPM',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--legacy',action='store_true')
    args=cli.parse_args()
    if args.legacy:profile=fixture()
    else:
        from lab43d import platform
        profile=platform('tcg')
    with profile:
        for role in (1,0):
            with tempfile.TemporaryDirectory() as td,lab.profile():trial(Path(td),args.legacy,role)
