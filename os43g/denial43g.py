"""Exercise native target, source and authority refusal before writing a byte."""
from lab43g import (platform,lab,fixture,hardware,receipts,Path,tempfile,patch,contextlib,
                     ticket,code,sha,FULL,TOTAL)
from secure43 import denied

def refuse(m,name,phase='ready',**hw):
    original=m.disk.read_bytes()
    archive=m.archive.read_bytes()
    var=m.path/'vars.fd'
    enrolled=var.read_bytes()
    if name=='setup':var.write_bytes(Path(lab.v.c.VARS).read_bytes())
    tpm=patch.object(lab.m,'attach',lambda _:contextlib.nullcontext())
    more=[]
    if name=='extra':
        twin=m.path/'twin.img'
        twin.write_bytes(m.original)
        more=['-drive','if=none,format=raw,id=twin,file='+str(twin),'-device','virtio-blk-pci,drive=twin,addr=0d']
    with (tpm if name=='no-tpm' else contextlib.nullcontext(),
          hardware(hw.pop('eui',m.eui),**hw),m.attach(),lab.vm(m.path,1,m.raw,secure=True,extra=more) as g):
        denied(g,m.path)
        assert not lab.counters(g,'spare')[0]
        assert receipts(m) in ([],['TRUSTED']),receipts(m)
        if more:assert not lab.counters(g,'twin')[0] and twin.read_bytes()==m.original
        print('DENY',name,phase,receipts(m),lab.counters(g,'release')[0],flush=True)
    var.write_bytes(enrolled)
    if phase is None:m.audit(original,archive)
    else:m.audit_state(phase,original,archive)

def test(m):
    refuse(m,'no-grant',None)
    assert ticket(m.state,m.info['grant'])==m.info['ready']
    for name,kwargs in [('wrong-eui',{'eui':m.eui^1}),('wrong-slot',{'slot':13}),('writable-archive',{'readonly':False}),
                        ('extra',{}),('setup',{}),('no-tpm',{})]:
        refuse(m,name,**kwargs)
    for name,offset in [('foreign-claim',51200000),('middle',32768000),('last',67108863),
                        ('inactive-bank',lab.bank_offset(1)+8192)]:
        m.blank()
        with m.disk.open('r+b') as file:file.seek(offset);file.write(b'P')
        refuse(m,name)
    m.blank()
    for name,offset in [('archive-role',51200016),('archive-data',lab.bank_offset(0)+3000)]:
        data=bytearray(m.copy);data[offset]^=1
        m.archive.write_bytes(data)
        refuse(m,name)
    m.archive.write_bytes(m.copy)
    m.run(TOTAL,FULL)
    m.run(0,['TRUSTED','SEALED','VERIFIED'])
    m.blank()
    refuse(m,'spent-blank','spent')
    with m.disk.open('r+b') as file:file.seek(51200000);file.write(m.info['pending'])
    refuse(m,'spent-partial','spent')
    print('PASS original ticket cannot install a second blank disk')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),False) as m:test(m)
