"""Verify stale authorizations on disposable Q35 installations with real NV state."""
from lab43g import (code,lab,fixture,platform,Path,tempfile,ticket,hardware,receipts,time)
from denial43g import refuse

def advance(m,kind):
    # Simulate one later legitimate publication on an independent test fixture.
    # The old archive, signed recovery medium and replacement ticket stay fixed.
    index=bytes.fromhex('01505a35' if kind=='catalog' else '01505a42')
    digest=code.sha(b'R43G subsequent '+kind.encode())
    old=m.catalog if kind=='catalog' else m.anchor
    new=code.sha(old+digest)
    with lab.lab42.tpm_lab.wire(m.state,False) as s:
        s.settimeout(8)
        def command(buf,expected):
            s.sendall(buf)
            result=s.recv(512)
            while len(result)<len(expected):
                block=s.recv(512)
                assert block
                result+=block
            assert result==expected,result.hex()
        ok=bytes.fromhex('80010000000a00000000')
        command(bytes.fromhex('80010000000c000001440000'),ok)
        command(code.EXTEND.replace(code.INDEX,index)+digest,code.ACK)
        command(bytes.fromhex('80010000000c000001450000'),ok)
    if kind=='catalog':m.catalog=new
    else:m.anchor=new
    print('ADVANCE',kind,old.hex(),digest.hex(),new.hex(),flush=True)

def missing(m):
    with hardware(m.eui),m.attach(),lab.vm(m.path,1,m.raw,secure=True,mirror=False) as g:
        deadline=time.monotonic()+90
        while b'PZREL:FAIL' not in lab.serial(m.path):
            assert time.monotonic()<deadline and not g.log.read_bytes()
            time.sleep(.05)
        assert not g.log.read_bytes() and not receipts(m)
        assert not lab.counters(g,'release')[0] and not lab.counters(g,'spare')[0]
        assert 'rescue' not in {b.get('device') for b in g.qmp('query-blockstats')}
        print('DENY missing-archive ready [] 0',flush=True)
    m.audit_state('ready',bytes(67108864))

def test(m,kind):
    if kind=='ticket':
        other=code.policy(m.pair,m.pin,m.primary,m.catalog,m.eui^1)
        assert ticket(m.state,other['grant'])==other['ready']!=m.info['ready']
        print('DIFFERENT',m.eui^1,other['grant'].hex(),other['ready'].hex(),flush=True)
        m.info['foreign']=other['ready']
        refuse(m,'different-ticket','foreign')
    else:
        if kind=='catalog':
            missing(m)
            refuse(m,'namespace',nsid=2)
        advance(m,kind)
        refuse(m,'stale-'+kind)
    assert m.disk.read_bytes()==bytes(67108864)
    print('PASS authority',kind,flush=True)

if __name__=='__main__':
    with platform('tcg'),lab.profile():
        for kind in ('catalog','release','ticket'):
            with tempfile.TemporaryDirectory() as td,fixture(Path(td),kind!='ticket') as m:test(m,kind)
