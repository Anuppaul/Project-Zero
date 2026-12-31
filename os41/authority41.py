"""Exercise the display service boundary with a separately signed Ring 3 client."""
from check41 import *
from independent40 import key,modulus,signed,pack,media40

def run_client(path):
    root,pub=key(),key()
    keys=[packages()[1]['keys0001'][256:512],modulus(pub)]
    (path/'root.le').write_bytes(modulus(root))
    for i in [1,2]:(path/('keys000%d.pzkeys'%i)).write_bytes(signed(pack.policy(i,0,keys[:i]),root))
    mod,ps=media40.provision(path)
    state,raw=install(path,2,mod,ps)
    body=dist.application(dist.TALLY,1,1)
    # Retain the app's exact return checks. It cannot open the window if
    # any of the three display calls returns anything other than -13.
    for code in [14,15,16]:
        prefix=bytes.fromhex('c785d8000000')
        old=prefix+struct.pack('<I',code-5)
        assert body.count(old)==1
        body=body.replace(old,prefix+struct.pack('<I',code))
    # A non-multiple of eight exercises the integer comparison tail.
    progress=dist.client.control(12,139,270,36,0x70e6c6,4)
    assert body.count(progress)==1
    body=body.replace(progress,dist.client.control(13,139,17,36,0x70e6c6,4))
    ps[T1]=signed(body,pub)
    (path/'nv.img').write_bytes(dist.media([ps[T1]]))
    with Service() as srv,session41(path,2,mod,raw,state,srv) as args:
        x=Screen(*args,ps,srv);x.setup(raw)
        x.frame();x.select(0);x.apply(T1)
        epoch=x.reg(28)
        x.launch_app(2,2,T1,0)
        x.key('up',True);x.app(2,T1,1)
        x.frame(mode=1,scale=2)
        assert x.reg(28)==epoch==1 and not x.reg(40) and not x.reg(44)
        x.check();x.stop()
        print('PASS separately signed Ring 3 calls 14 15 16 returned -13, unchanged mode and epoch',epoch)
    assert m.nv(state)==x.oracle.digest()
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp,profile():run_client(Path(tmp))
