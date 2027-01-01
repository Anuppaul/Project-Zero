"""Wrong capacities, tail ownership, wrong namespace and spent grants."""
from lab43h import (lab,platform,Path,tempfile,fixture,Expected,hardware,receipts,maintenance,
                    TOTAL,FULL,ticket,code,sha)
from secure43 import denied

def reject(m,tag,expected,phase='ready',trusted=False,**hw):
    with (maintenance(),hardware(hw.pop('eui',m.eui),**hw),m.attach(),
          lab.vm(m.path,1,m.raw,secure=True) as g):
        denied(g,m.path)
        assert not lab.counters(g,'spare')[0]
        assert receipts(m)==(['TRUSTED'] if trusted else []),(tag,receipts(m))
        print('DENY',tag,phase,m.disk.stat().st_size//512,receipts(m),lab.counters(g,'release')[0],flush=True)
    m.audit_state(phase,expected)

class Sparse:
    def __init__(self,sectors):self.sectors=sectors
    def check(self,path):
        st=path.stat()
        assert st.st_size==self.sectors*512 and st.st_blocks==0
        return 'sparse-no-blocks'

def controls(m):
    # Only the low 32 bits of this deliberately wrong size match the grant.
    high=m.sectors+2**32
    with m.disk.open('wb') as f:f.truncate(high*512)
    reject(m,'high-alias',Sparse(high))
    for tag,n in [('one-less',m.sectors-1),('one-more',m.sectors+1),('archive-size',131072)]:
        m.blank(n)
        reject(m,tag,Expected(n,{}))
    m.blank()
    reject(m,'other-eui',Expected(m.sectors,{}),eui=m.eui^1)
    reject(m,'other-ns',Expected(m.sectors,{}),nsid=2)
    reject(m,'writable-archive',Expected(m.sectors,{}),readonly=False)
    for tag,at in [('old-gpt',131071),('tail-start',131072),('last-gap',m.sectors-34),
                   ('rear-table',m.sectors-33),('last-sector',m.sectors-1)]:
        m.blank()
        value=bytes(511)+b'H'
        with m.disk.open('r+b') as f:f.seek(at*512);f.write(value)
        reject(m,tag,Expected(m.sectors,{at:value}),trusted=True)
    m.blank()
    m.run(TOTAL,FULL)
    m.blank()
    reject(m,'spent-blank',Expected(m.sectors,{}),'spent',True)
    print('PASS capacity, namespace, tail, source and replay controls')

def wrong_grant(m):
    # Change only the capacity in the external grant, keep the same installed
    # media, primary selector digest, EUI, pair, catalog and TPM anchors.
    other=code.policy(m.pair,m.pin,m.primary,m.catalog,m.eui,m.sectors+1)
    actual=ticket(m.state,other['grant'])
    assert actual==other['ready']!=m.info['ready']
    m.info['foreign']=actual
    print('OTHER',m.sectors+1,other['grant'].hex(),actual.hex(),flush=True)
    reject(m,'other-ticket',Expected(m.sectors,{}),'foreign')
    print('PASS grant for adjacent size refused on matching hardware')

if __name__=='__main__':
    with platform('tcg'),lab.profile():
        for test in (controls,wrong_grant):
            with tempfile.TemporaryDirectory() as td,fixture(Path(td),authorize=test==controls) as m:test(m)
