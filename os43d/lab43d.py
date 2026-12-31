"""External lab launch and observation. Explicit accelerator, no silent fallback."""
import contextlib,os,subprocess
from unittest.mock import patch
import native43d as native
from lab43c import host,lab,postmortem

def options(argv,accel):
    if accel not in ('tcg','kvm'):raise ValueError(accel)
    if '-machine' not in argv:return argv
    argv=list(argv)
    i=argv.index('-machine')+1
    parts=argv[i].split(',')
    if parts[0] not in ('pc','q35') or parts.count('accel=tcg')!=1 or '-accel' in argv:
        raise RuntimeError(('unexpected QEMU machine',argv[i]))
    parts[parts.index('accel=tcg')]='accel='+accel
    argv[i]=','.join(parts)
    if accel=='kvm':
        cpu=argv.index('-cpu')+1
        if argv[cpu].split(',')[0]!='qemu64':raise RuntimeError(argv[cpu])
        argv[cpu]='host'+argv[cpu][6:]
    # Keep QMP and serial. Avoid unbounded per-interrupt logging in tmpfs.
    if '-d' in argv:
        i=argv.index('-d')
        if argv[i:i+4]==['-d','int','-D','exceptions.log']:del argv[i:i+4]
    return argv

@contextlib.contextmanager
def platform(accel):
    if not __debug__:raise RuntimeError('enable verification assertions')
    if accel not in ('tcg','kvm'):raise ValueError(accel)
    if accel=='kvm':
        from probe43d import check
        if not check(accel,'pc'):raise SystemExit(2)
    machine=lab.lab42.machine
    popen=subprocess.Popen
    emulator=None
    def launch(argv,**kw):
        nonlocal emulator
        proc=popen(options(argv,accel),**kw)
        if '--tpm2' in argv and '--ctrl' in argv and 'socket' in argv:emulator=proc
        return proc
    @contextlib.contextmanager
    def checked(path,*args,**kw):
        with machine(path,*args,**kw) as g:
            model='tpm-tis' if lab.m.attach is host.attach else None
            host.vtpm.check(g.qmp,accel,model)
            g.tpm_process=emulator if model else None
            try:yield g
            except Exception:
                try:postmortem(g,path)
                except Exception as err:print('STOP diagnostic failed',repr(err),flush=True)
                raise
    old=os.umask(0o077)
    try:
        with (patch.object(subprocess,'Popen',launch),patch.object(lab.m,'attach',host.attach),
              patch.object(native.work.block,'emit',native.work.emit),
              patch.object(lab.lab42,'machine',checked),patch.object(lab.native,'image',native.image)):
            yield
    finally:os.umask(old)
