"""Exercise all three DBES request selectors from a signed, ordinary application."""
from check42 import *
from independent40 import key,modulus,signed,pack,media40
def test(path):
    root,pub=key(),key()
    keys=[packages()[1]['keys0001'][256:512],modulus(pub)]
    (path/'root.le').write_bytes(modulus(root))
    for i in (1,2):(path/('keys000%d.pzkeys'%i)).write_bytes(signed(pack.policy(i,0,keys[:i]),root))
    mod,ps=media40.provision(path)
    body=dist.application(dist.TALLY,1,1)
    for code in (17,18,19):
        prefix=bytes.fromhex('c785d8000000')
        old=prefix+struct.pack('<I',code-8)
        assert body.count(old)==1
        body=body.replace(old,prefix+struct.pack('<I',code))
    ps[T1]=signed(body,pub)
    with Service() as srv:
        raw,image,l=prepare(path,2,mod,ps,srv)
        old=(path/'release.img').read_bytes()
        with machine(path,2,raw) as g,patch.object(m,'stats',lambda g:counters(g,'work')):
            x=Build(g,*boot(g,path,0),ps,srv);x.setup(raw)
            x.select(0);x.apply(T1);x.menu()
            preview=x.preview42(initial(image),l,0x5600)
            x.launch_app(2,2,T1,0)
            x.key('up',True);x.app(2,T1,1)
            private(x,True)
            assert x.u(abi.B)==1 and g.memory(x.p+abi.OUT,abi.BANK)==preview
            assert not counters(g,'release')[0] and old==(path/'release.img').read_bytes()
            x.check();x.stop()
        state=str(path/'tpm')
        assert enroll(state)==anchor42(initial(image)) and m.nv(state)==x.oracle.digest()
        print('PASS signed Ring 3 calls 17 18 19 returned -13, live preview unchanged, no OS writes')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():test(Path(tmp))
