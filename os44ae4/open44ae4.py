"""Operator input for the managed or provisioned direct HTTPS profile. Only QMP key and button events."""
from session44ae4 import Session,rig,machine,install,launch,catalog,lab,close,Path
from verify44e import type_in
import argparse,ipaddress,native44g

def run(out,addresses):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            x.key('f1');x.key('f2');x.key('esc')
            for i,s in enumerate(addresses):
                state=type_in(b,s)
                b.capture('address-%02d'%i)
                print('STATUS',state[3])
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
    cli.add_argument('--origin-ip',type=ipaddress.IPv4Address,help='Assigned public IPv4 for a single direct HTTPS origin on an authorized network')
    cli.add_argument('addresses',nargs='+')
    opt=cli.parse_args()
    for s in opt.addresses:
        if not 0<len(s)<=38 or not set(s)<=set('abcdefghijklmnopqrstuvwxyz0123456789./:- '):
            cli.error('enter 1 to 38 lowercase letters, digits, spaces or ./:-')
    if opt.origin_ip:
        ip=opt.origin_ip
        if not ip.is_global or ip.is_multicast or len(opt.addresses)!=1:
            cli.error('direct mode requires one public unicast IPv4 and one HTTPS URL')
        target=opt.addresses[0]
        if not target.startswith('https://') or '.' not in target[8:].split('/')[0] or ' ' in target:
            cli.error('supply the HTTPS hostname for SNI and DNS SAN verification')
        native44g.origin_ipv4=ip
        native44g.direct_port=443
    run(opt.capture,opt.addresses)
