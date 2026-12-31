"""External QEMU and TPM observation. All guest operations are native."""
import native43c as code
import contextlib,os,struct,sys
from unittest.mock import patch
sys.path.insert(0,str(code.HERE.parent/'os43b'))
import resident43b as host
import lab43 as lab

def postmortem(g,path):
    # Preserve the observed receipt even if a later QMP read fails.
    log=g.log.read_bytes()
    print('STOP receipt',log.hex(),'serial tail',lab.serial(path)[-240:],flush=True)
    if g.proc.poll() is not None:return
    r=g.regs()
    print('STOP CPU',[(k,hex(r[k])) for k in ('RIP','RSP','R15','RDX','CR3')],flush=True)
    if len(log)>=32 and log[-32:-24]==b'PZFAIL02':
        report=struct.unpack_from('<Q',log,len(log)-8)[0]
        if report==r['R15'] and report+code.DIAG+40<=g.ram*1024**2:
            print('STOP ATA',g.memory(report+code.DIAG,40).hex(),flush=True)
    for name in ('release','rescue'):print('STOP',name,lab.counters(g,name),flush=True)

@contextlib.contextmanager
def fixture(original=False):
    if not __debug__:raise RuntimeError('enable verification assertions')
    original_machine=lab.lab42.machine
    @contextlib.contextmanager
    def checked(path,*args,**kw):
        with original_machine(path,*args,**kw) as g:
            model='tpm-tis' if lab.m.attach is host.attach else None
            host.vtpm.check(g.qmp,'tcg',model)
            try:yield g
            except Exception:
                try:postmortem(g,path)
                except Exception as err:print('STOP incomplete observation',repr(err),flush=True)
                raise
    old=os.umask(0o077)
    try:
        with (patch.object(lab.m,'attach',host.attach),
              patch.object(lab.lab42,'machine',checked),
              patch.object(lab.native,'image',code.legacy if original else code.image)):
            yield
    finally:os.umask(old)
