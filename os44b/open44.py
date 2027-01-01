"""Owner workflow. Provision a disposable NVMe pair, then open the file via Files."""
from pathlib import Path
import argparse
from verify44b import mount, state
from lab44b import rig, machine, install, launch, catalog, close, frame, page_state, lab, sha
from access44 import DELIVERED, READS, SLOT


def sample():
    # Keep all five records in view while splitting tokens at deliberate
    # boundaries. None of the padding comes from the installed application.
    content=bytearray(b'<html><body><h1>Morning journal</h1>')
    def cross(offset,before,after):
        prefix=before.encode()
        content.extend(b' '*(offset-len(prefix)-len(content)))
        content.extend(prefix)
        assert len(content)==offset
        content.extend(after.encode())
    cross(2047,'<p>','ভোরের আলো</p>')
    cross(4096,'<p>Sky &am','p; water</p>')
    cross(32768,'<p','>নদীর ধারে</p>')
    cross(65536,'<p>The sun ri','ses</p>')
    cross(98304,'</bo','dy></html>')
    return bytes(content).ljust(131072,b'\n')


def run(file,dest,keys):
    name,raw=(file.name,file.read_bytes()) if file else ('dawn.html',sample())
    if not 1<=len(raw)<=1048576 or not name.lower().endswith('.html') or not 6<=len(name.encode())<=63:
        raise ValueError('provide a nonempty .html file up to 1 MiB with a name of 6 to 63 bytes')
    print('HTML',len(raw),sha(raw))
    dest.mkdir()
    with machine({name:raw}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa=launch(x,pkg)
            mount(x)
            x.key('o')
            def present(epoch):
                x.wait(lambda:state(x,pa)[5]>epoch or page_state(x,pa)[5]!=0,'browser result',180)
                if not x.u(SLOT):
                    raise ValueError('guest rejected the document or the read failed')
                assert state(x,pa)[5]>epoch
            present(0)
            frame(x,'opening',dest/'Zero-Browser-R44-B.png')
            if not file:
                expected=['Morning journal','ভোরের আলো','Sky & water','নদীর ধারে','The sun rises']
                rows=x.g.memory(pa[7],4096)
                assert [rows[n*80+4:n*80+4+rows[n*80]].decode() for n in range(5)]==expected
                assert state(x,pa)[2:4]==(1,5) and state(x,pa)[7]==64
                assert x.u(READS)==4 and x.u(DELIVERED)==len(raw)
                print('PASS 128 KiB aligned EOF, 64 packets, split UTF-8, entity, opening tag, word and closing tag')
            for i,key in enumerate(keys,1):
                epoch=state(x,pa)[5]
                x.key(key,True)
                present(epoch)
                frame(x,key,dest/f'{i:03d}-{key}.png')
            close(x)
            catalog(x,oracle)
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS PZFS session, disk and TPM checks')


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    ap=argparse.ArgumentParser()
    ap.add_argument('--html',type=Path)
    ap.add_argument('--capture',type=Path,required=True)
    ap.add_argument('keys',nargs='*')
    opt=ap.parse_args()
    if any(key not in ('pgdn','pgup','home','end','up','down') for key in opt.keys):
        ap.error('navigation keys are pgdn pgup home end up down')
    run(opt.html,opt.capture,opt.keys)
