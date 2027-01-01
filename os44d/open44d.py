"""Reproduce the three-tab QMP capture, optionally importing a local HTML file."""
from session44d import Session,rig,machine,install,launch,catalog,lab,close,files,Path
import argparse
import hashlib


def run(out,html,keys):
    out.mkdir()
    payload={}
    if html:
        if not html.name.lower().endswith('.html') or not 6<=len(html.name.encode())<=63:
            raise ValueError('expected an HTML filename of 6-63 bytes')
        if not 0<html.stat().st_size<=1048576:raise ValueError('expected 1 byte to 1 MiB')
        payload[html.name]=html.read_bytes()
        print('IMPORT',html.name,len(payload[html.name]),hashlib.sha256(payload[html.name]).hexdigest())
    with machine(payload) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            for key in ('t','l','b','a','n','g','l','a','ret','t','1'):b.key(key)
            assert b.web()[12:15]==(1,2,3) and b.web()[0]==0
            b.capture('Zero-Browser-R44-D')
            if html:
                b.key('o')
                x.wait(lambda:rig.ui(x)[0]==2,'Files')
                x.key('v');x.key('o')
                x.wait(lambda:b.disk()[5] or b.web()[3],'first file result',180)
                if not b.disk()[6]:raise ValueError('guest rejected the file')
                assert x.u(files.SLOT)==2 and b.web()[8]==1
                b.capture('opened')
            for i,key in enumerate(keys,1):
                b.key(key)
                b.capture(f'{i:03d}-{key}')
            close(x)
            catalog(x,oracle)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS three live tabs, desktop session, disk and TPM checks')


if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    cli=argparse.ArgumentParser()
    cli.add_argument('--html',type=Path)
    cli.add_argument('--capture',type=Path,required=True)
    cli.add_argument('keys',nargs='*')
    opt=cli.parse_args()
    if any(k not in ('up','down','home','end','pgup','pgdn','f','1','2','3','r','g','h') for k in opt.keys):
        cli.error('choose up down home end pgup pgdn f 1 2 3 r g h')
    run(opt.capture,opt.html,opt.keys)
