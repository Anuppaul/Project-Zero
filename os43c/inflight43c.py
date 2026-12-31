"""Cut each publication drive while the guest is waiting for its actual flush."""
from lab43c import lab,code,fixture
from retry43c import Flush,cached,cut
from pathlib import Path
import tempfile,struct,time

def run(path):
    mod,ps=lab.packages()
    with lab.Service() as srv:
        raw,img,l=lab.init(path,1,mod,ps,srv)
        old=lab.initial(img)
        state=str(path/'tpm')
        disks=[path/'release.img',path/'rescue.img']
        seed=[p.read_bytes() for p in disks]
        next_bank=None
        for role,name in [(1,'archive'),(0,'primary')]:
            hold=Flush(disks[role],None)
            with cached(path,raw) as (g,primary,mirror):
                try:
                    x=lab.Build(g,*lab.boot(g,path,0),ps,srv)
                    x.key('down')
                    slot=x.preview42(old,l,0x5601)
                    if next_bank is not None:assert slot==next_bank
                    next_bank=slot
                    pos=lab.bank_offset(1)
                    updated=[s[:pos]+slot+s[pos+len(slot):] for s in seed]
                    drive=(primary,mirror)[role]
                    drive.file=hold
                    x.publish()
                    assert hold.started.wait(65),'no dirty barrier'
                    end=time.monotonic()+4
                    while True:
                        row=struct.unpack('<4sIQ6I',g.memory(x.p+code.DIAG,40))
                        tag,selected,ret,alt,mask,ticks,wraps,reason,port=row
                        if alt&128 and ticks>code.HZ//10:break
                        assert time.monotonic()<end,row
                        time.sleep(.01)
                    prefix='copy43_' if role else 'disk42_'
                    assert tag==b'ATAC' and selected==role and mask==reason==0 and port==0xb008
                    assert ret-x.p+l['report']==l[prefix+'complete']+13
                    assert drive.stats()==(lab.abi.BANK,0,lab.abi.BANK)
                    assert primary.ram==(seed[0] if role else updated[0]) and mirror.ram==updated[1]
                    if role:assert primary.stats()==(0,0,0)
                    else:assert mirror.stats()==(lab.abi.BANK,1,0)
                    print('WAIT',name,'role',role,'status',hex(alt),'ticks',ticks,'primary',primary.stats(),'mirror',mirror.stats(),flush=True)
                    cut(g)
                finally:hold.drop.set()
            assert [p.read_bytes() for p in disks]==[seed[0],seed[1] if role else updated[1]]
            assert lab.enroll(state)==lab.anchor42(old) and lab.m.nv(state)==lab.Oracle(raw).digest()
            print('PASS cut during',name,'flush, generation 0, both TPM indices intact',flush=True)
        with lab.vm(path,1,raw) as g:
            x=lab.Build(g,*lab.boot(g,path,0),ps,srv)
            assert b'PZ43:REPAIR' not in lab.serial(path)
            x.key('down')
            assert x.preview42(old,l,0x5601)==next_bank
            x.publish()
            y=lab.Build(g,*lab.boot(g,path,1),ps,srv)
            y.shortcut(1)
            y.frame()
            y.stop()
        assert [p.read_bytes() for p in disks]==updated
        assert lab.enroll(state)==lab.anchor42(next_bank) and lab.m.nv(state)==lab.Oracle(raw).digest()
        print('PASS identical retry committed once, generation 1, both full media and TPM verified',flush=True)

if __name__=='__main__':
    with fixture(),tempfile.TemporaryDirectory() as td,lab.profile():run(Path(td))
