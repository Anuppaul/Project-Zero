"""Operator input for the Q35 test origin. Only QMP key and button events."""
from session44e import Session,rig,machine,install,launch,catalog,lab,close,Path
from verify44e import origin,type_in
import argparse

def run(out,addresses):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o),origin(m) as requests:
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            x.key('f1');x.key('f2');x.key('esc')
            for i,s in enumerate(addresses):
                before=len(requests)
                state=type_in(b,s)
                b.capture('address-%02d'%i)
                print('STATUS',state[3],'requests',len(requests)-before)
            close(x)
            catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS session closed, catalog, disk and TPM checks')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('--capture',type=Path,required=True)
    cli.add_argument('addresses',nargs='+')
    opt=cli.parse_args()
    for s in opt.addresses:
        if not 0<len(s)<=38 or not set(s)<=set('abcdefghijklmnopqrstuvwxyz0123456789./:- '):
            cli.error('enter 1 to 38 lowercase letters, digits, spaces or ./:-')
    run(opt.capture,opt.addresses)
