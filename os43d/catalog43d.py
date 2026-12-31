"""Hold a selected sector write or the first dirty writeback on the disposable secondary ATA catalog."""
from pathlib import Path
from unittest.mock import patch
import argparse,contextlib,subprocess,tempfile,threading,time
from lab43d import host,lab,native,platform
from volatile43 import Cache
import lab36

def trial(path,case,sector):
    mod,ps=lab.packages()
    real=subprocess.Popen
    check=lab36.check_manager
    state=str(path/'tpm')
    started=None
    fault=None
    medium=None
    release=threading.Event()
    def delay():
        nonlocal started
        assert started is None
        started=time.monotonic()
        if release.wait(5.25 if case=='slow' else 45):
            raise ConnectionResetError
    class Storage(bytearray):
        def __setitem__(self,address,value):
            if address.start<=951*512<address.stop:
                print('WRITE 951 bytes',len(value),'prior',medium.stats(),flush=True)
                delay()
            super().__setitem__(address,value)
    with contextlib.ExitStack() as stack:
        def launch(args,**kw):
            nonlocal medium
            if '-machine' in args:
                assert medium is None
                disk=Path(kw['cwd'])/'work.img'
                medium=stack.enter_context(Cache(disk))
                class Persistence:
                    def write_bytes(self,data):
                        if not sector and started is None:delay()
                        if sector:(path/'committed.img').write_bytes(data)
                        return disk.write_bytes(data)
                if sector:medium.ram=Storage(medium.ram)
                medium.file=Persistence()
                assert sum('file=work.img,' in s for s in args)==1
                args=[s.replace('file=work.img,','file='+medium.url+',') for s in args]
            return real(args,**kw)
        class Guest(lab.v.Guest):
            def wait(self,*a,**kw):
                host.vtpm.check(self.qmp,'tcg','tpm-tis')
                return super().wait(*a,**kw)
        def observer(g,p):
            nonlocal fault
            try:check(g,p)
            except RuntimeError:
                fault=lab.t.qwords(g,p+0x195000,16)
                print('TIMEOUT',case,'elapsed',round(time.monotonic()-started,4),
                      'status',hex(fault[10]),'result',fault[11]-2**64,'polls',fault[9],flush=True)
                release.set()
                raise
        emitter=native.work.original if case=='legacy' else native.work.emit
        with patch.object(subprocess,'Popen',launch),patch.object(lab36,'check_manager',observer), \
             patch.object(native.work.block,'emit',emitter),patch.object(lab.v,'Guest',Guest):
            try:
                _,raw=lab.install(path,1,mod,ps)
            except RuntimeError as err:
                assert str(err)=='manager stopped before completion' and case!='slow'
                assert started and fault and fault[1]==4 and fault[10]&128 and fault[11]==2**64-110
                if sector:
                    assert fault[5:7]==(441,11) and fault[13]==951
                    saved=(path/'committed.img').read_bytes()
                    gen,cat=lab.m.snapshot(saved)
                    assert gen==3 and lab.m.nv(state)==lab.m.sha(cat[16:48]+lab.m.sha(cat))
                    print('PASS',case,'write fault latched at 951, prior catalog and TPM at 3',flush=True)
                else:
                    assert medium.stats()[1]==0 and medium.stats()[2]>0
                    assert lab.m.nv(state)==lab.m.genesis(mod)
                    print('PASS',case,'fault latched, no durable writes, TPM unchanged',flush=True)
            else:
                assert case=='slow' and started and not fault and medium.barriers>0 and not medium.dirty
                assert lab.m.nv(state)==lab.Oracle(raw).digest()
                print('PASS slow catalog survived delay across clock rollover',medium.stats(),flush=True)
            finally:release.set()

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sector',action='store_true')
    opts=parser.parse_args()
    with platform('tcg'),lab.profile():
        for case in ('legacy','slow','timeout'):
            with tempfile.TemporaryDirectory() as td:trial(Path(td),case,opts.sector)
