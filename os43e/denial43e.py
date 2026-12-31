"""VM refusal checks. Even the active bank needs repair in each case."""
from lab43e import lab,code,platform,fixture,tempfile,Path,patch,contextlib
from secure43 import denied

def exercise(m):
    before=m.damage('file',True)
    var=m.path/'vars.fd'
    keys=var.read_bytes()
    cases=[('front',512+500),('rear',len(before)-12),('fat',(code.FIRST+32)*512+480),
           ('dir',m.file-290),('claim',code.media.ID*512+16),
           ('duplicate',None),('archive',None),('setup',None),('no-tpm',None)]
    for name,off in cases:
        primary=bytearray(before)
        archive=bytearray(m.copy)
        if off is not None:primary[off]^=0xa5
        if name=='archive':archive[lab.bank_offset(0)+2048]^=1
        m.disk.write_bytes(primary)
        m.archive.write_bytes(archive)
        var.write_bytes(Path(lab.v.c.VARS).read_bytes() if name=='setup' else keys)
        twin=m.path/'twin.img'
        extra=[]
        if name=='duplicate':
            twin.write_bytes(primary)
            extra=['-drive','format=raw,if=none,id=twin,file='+str(twin),
                   '-device','virtio-blk-pci,drive=twin,bootindex=4']
        attach=patch.object(lab.m,'attach',lambda _:contextlib.nullcontext())
        with (attach if name=='no-tpm' else contextlib.nullcontext(),m.attach(),
              lab.vm(m.path,m.n,m.raw,secure=True,extra=extra) as g):
            denied(g,m.path)
            log=lab.serial(m.path)
            result=[s[6:].decode() for s in log.splitlines() if s.startswith(b'PZ43E:')]
            print('DENY',name,result,flush=True)
            assert not lab.counters(g,'spare')[0]
            assert all(s not in log for s in (b'PZ43:REPAIR',b'PZ43E:VERIFIED',b'PZREL:SUCCESS'))
            expected=[] if name in ('claim','duplicate','setup','no-tpm') else ['SOURCE']
            if name=='archive':expected+=['ADMITTED']
            assert result==expected,log[-240:]
            if extra:
                assert not lab.counters(g,'twin')[0] and twin.read_bytes()==primary
        m.audit(primary,archive)
        print('PASS',name,'no writes or resident entry',flush=True)

if __name__=='__main__':
    with platform('tcg'),tempfile.TemporaryDirectory() as td,lab.profile(),fixture(Path(td)) as m:exercise(m)
