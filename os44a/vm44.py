"""External Q35 fixture. Issue packages, send QMP key events and observe guest state."""
from contextlib import contextmanager
from pathlib import Path
import argparse
import hashlib
import struct
import tempfile
import time
from unittest.mock import patch

from PIL import Image
from browser44 import HERE, IDENT, TITLE, book, dist, lab
from package44 import NAME, issue, release, verify
import audit40 as audit
import lab43u as rig


def sha(data):
    return hashlib.sha256(data).hexdigest()


@contextmanager
def machine(custom=None):
    source = lab.packages
    if custom is None:
        root, files = release()
    else:
        root, files = verify(issue(custom), custom)

    def packages():
        _, ps = source()
        ps.update(files)
        return root, ps

    with rig.platform('tcg'), lab.profile(), tempfile.TemporaryDirectory() as td, \
            patch.object(lab, 'packages', packages), rig.fixture(Path(td), 131072) as m:
        rig.Model(m).execute('format')
        assert m.raw == (m.path/'work.img').read_bytes()
        pkg = files[NAME]
        damaged = bytearray(pkg)
        damaged[-1] ^= 1
        medium = dist.media([bytes(damaged), pkg])
        (m.path/'nv.img').write_bytes(medium)
        yield m, pkg, medium


@contextmanager
def reboot(m):
    # After install the desktop has another catalog entry. Validate the new
    # snapshot directly and compare the launched window across boots.
    extra = ('-drive', f'format=raw,if=none,id=replica,werror=report,rerror=report,file={m.path}/replica.img',
             '-device', 'nvme,id=copyctl,serial=PZ43M-DUP,addr=0c,max_ioqpairs=8',
             '-device', f'nvme-ns,bus=copyctl,drive=replica,nsid=1,eui64={m.eui^1}')
    with rig.k.profile_memory(), rig.hardware(m.eui), \
            lab.vm(m.path, 1, m.raw, secure=True, mirror=False, extra=extra) as g:
        x = lab.Build(g, *lab.boot(g, m.path, 0), m.ps, m.srv)
        assert b'PZ43:SECURE' in lab.serial(m.path)
        lab.private(x)
        x.frame('installed_desktop')
        try:
            yield x
        finally:
            if g.proc.poll() is None:
                x.stop()


def catalog(x, oracle):
    x.stop()
    assert x.g.disk.read_bytes() == oracle.raw
    assert x.g.memory(x.p+audit.CAT, 5120) == oracle.cat
    assert x.g.memory(x.p+audit.store.CURRENT, 32) == oracle.digest()
    assert x.u(audit.REG+8) == 1 and not x.u(audit.PENDING)
    assert x.g.memory(x.p+rig.U+0xc00, 384) == oracle.cat[64:448]
    x.start()


def install(x, oracle, pkg):
    catalog(x, oracle)
    x.key('f1')
    x.key('f4')
    for i in range(2):
        assert rig.ui(x)[0] == 11 and x.u(rig.U+232) == 0xffffffb6
        if i == 0:
            x.key('ret')
    catalog(x, oracle)
    print('PASS bad signature rejected at preview and confirmation, disk unchanged')
    x.key('down')
    assert not x.u(rig.U+232)
    info = struct.unpack('<8I12s', x.g.memory(x.p+rig.U+0xb40, 44))
    assert info[:5] == (1, IDENT, 1, 2, 8) and info[-1] == TITLE, info
    x.key('ret')
    assert rig.ui(x)[2] == b'Application installed'
    oracle.commit(pkg)
    catalog(x, oracle)
    print('PASS installation', oracle.gen, len(oracle.raw), sha(oracle.raw), sha(pkg))


def launch(x, pkg, cold=False):
    if cold:
        x.key('f1')
    assert rig.ui(x)[0] == 1 and not x.u(rig.U+132)
    for key in ('down','down','ret'):
        x.key(key)
    x.wait(lambda: x.u(lab.LIVE) == 2 and not x.u(rig.U+128), 'slot 2')
    pa = [e & 0xfffff000 for e in audit.m.arena(x.g,x.p)[64:96]]
    x.wait(lambda: x.g.memory(pa[4]+120,8) == struct.pack('<Q',1), 'first paint')
    x.stop()
    assert all(pa[:9]) and not any(pa[9:]) and len(set(pa[:9])) == 9
    length = struct.unpack_from('<I',pkg,20)[0]
    assert x.g.memory(pa[8],4096) == pkg[256:256+length].ljust(4096,b'\xcc')
    assert x.g.memory(pa[6],4096) == pkg[65792:69888]
    assert struct.unpack('<4Q', x.g.memory(x.p+audit.b.C+128,32)) == (1,8,length,IDENT)
    gen = audit.b.row(x.g,x.p,2)[0]
    assert struct.unpack('<Q8xQQ', x.g.memory(pa[4],32)) == (gen,2,IDENT)
    assert audit.b.cap(x.g,x.p,2)[:3] == (2,2,gen)
    for i, slot, flags in [(1,4,7),(3,5,7),(4,8,5),(20,6,5),(21,7,7)]:
        entry, = struct.unpack('<Q',x.g.memory(pa[3]+8*i,8))
        assert (entry & ~0x60) == (pa[slot] | flags | (int(i != 4)<<63))
    print('PASS live RX and RO, private RW/NX, UI right 8, slot 2 generation',gen)
    x.start()
    lab.private(x,True)
    return pa


def close(x):
    x.key('esc',True)
    x.wait(lambda: not x.u(audit.pool(2)) and not x.u(lab.LIVE+512), 'release')
    x.stop()
    assert not any(audit.m.arena(x.g,x.p)[64:96])
    assert audit.b.cap(x.g,x.p,2)[4] == 0
    x.start()
    print('PASS closed, frames and capability released')


def page_state(x, pa):
    return struct.unpack('<7I', x.g.memory(pa[4]+512,28))


def frame(x, name, output=None):
    digest = x.frame(name)
    with Image.open(x.g.base/'screen.ppm') as im:
        if output is not None:
            im.save(output)
        k = im.width//640
        return digest,sha(im.crop((106*k,38*k,530*k,472*k)).tobytes())


EXPECTED = {
    1: [('Zero Browser',1),('Local HTML & links',0),('Reading guide',2,3,1),
        ('বাংলা',2,2,2),('External link',2,255,3),('Up Down Esc close',0)],
    2: [('বাংলা',1),('আমার বাংলা',0),('বাংলা ও English',0),('এক দুই তিন',0),
        ('Reading guide',2,3,1),('Start page',2,1,2)],
    3: [('Reading guide',1),('Every page lives in',0),('this signed book.',0),
        ('Navigation',3),('N selects a link.',0),('Enter opens it.',0),
        ('Backspace goes back.',0),('Home or End jumps.',0),('Page Up / Page Down',0),
        ('moves one screen.',0),('বাংলা',2,2,1),('Start page',2,1,2)]
}


def verify_rows(x,pa,page):
    expected = bytearray(4096)
    for i,(name,kind,*link) in enumerate(EXPECTED[page]):
        data = name.encode()
        struct.pack_into('<BBBB76s',expected,i*80,len(data),kind,*(link or [0,0]),data)
    assert x.g.memory(pa[7],4096) == expected


def keypress(x,pa,key):
    # Wait through a client yield after the key has been consumed. Idle keys
    # such as Backspace at the start have no new render epoch.
    start = time.monotonic()
    x.key(key,True)
    def beat():
        return int.from_bytes(x.g.memory(pa[4]+64,8),'little')
    old = beat()
    x.wait(lambda: beat() >= old+2, 'client yield')
    return round(1000*(time.monotonic()-start))


def verify_pixels(x,doc,top,focus,status):
    # Host-only independent HarfBuzz projection, reference line breaking,
    # glyph masks and scalar RGB blending from the R36 differential suite.
    from oracle36 import text_image
    with Image.open(x.g.base/'screen.ppm') as im:
        k = im.width//640
        for i in range(7):
            accent = None
            if i == 6:
                text = ['N Link  Enter  Bksp','Local links only','Cannot read page'][status]
            elif top+i >= len(EXPECTED[doc]):
                text = ' '
            else:
                text, style, *_ = EXPECTED[doc][top+i]
                if style == 2:
                    text = '> '+text
                    if focus == top+i+1:
                        accent = 0xcefbff
                elif style in (1,3):
                    accent = 0xf9db7a
            n = len(text.encode())
            ref = text_image(text,n,n,400,56,0x132539).copy()
            if accent:
                ref.paste((accent>>16, (accent>>8)&255, accent&255),(0,53,400,56))
            y = 67+i*57
            seen = im.crop((118*k,y*k,518*k,(y+56)*k))
            assert seen.tobytes() == ref.resize(seen.size,Image.Resampling.NEAREST).tobytes(), (text,i)


def navigate(x,pa,out):
    steps = [
        ('','index',1,0,0,0,0),('n','selected',1,0,3,0,0),('ret','guide',3,0,0,1,0),
        ('pgdn','lower',3,6,0,1,0),('pgup','upper',3,0,0,1,0),('end','bottom',3,6,0,1,0),
        ('home','top',3,0,0,1,0),('down','lower_one',3,1,0,1,0),('up','upper_one',3,0,0,1,0),
        ('n','reveal',3,5,11,1,0),('ret','bangla',2,0,0,2,0),('backspace','restore',3,5,11,1,0),
        ('backspace','restore_home',1,0,3,0,0),('n','second',1,0,4,0,0),('n','third',1,0,5,0,0),
        ('ret','blocked',1,0,5,0,1),('n','cycle',1,0,3,0,0),('n','choose',1,0,4,0,0),
        ('ret','direct',2,0,0,1,0)]
    screens = {}
    for epoch,(key,name,doc,top,focus,depth,status) in enumerate(steps,1):
        ms = keypress(x,pa,key) if key else 0
        actual = page_state(x,pa)
        assert actual == (doc,top,focus,len(EXPECTED[doc]),depth,status,epoch), (name,actual)
        verify_rows(x,pa,doc)
        print('VIEW',name,key or 'launch',*actual,'key_and_settle_ms',ms)
        dest = out/(name+'.png') if out and name in ('index','reveal','bangla','blocked') else None
        screens[name] = frame(x,name,dest)
        verify_pixels(x,doc,top,focus,status)
    for first, *others in [('selected','restore_home','cycle'),('guide','upper','top','upper_one'),
                           ('lower','bottom'),('reveal','restore'),('bangla','direct'),('second','choose')]:
        assert all(screens[first] == screens[t] for t in others)
    assert len({v[1] for v in screens.values()}) == 10
    print('PASS',len(steps),'views, independent full row pages, 133 independent control images, 10 distinct window captures')
    return screens['index']


def run(out=None):
    with machine() as (m, pkg, medium):
        oracle = lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa = launch(x,pkg)
            first = navigate(x,pa,out)
            assert first[0] != m.frame
            close(x)
            catalog(x,oracle)
            m.raw = x.g.disk.read_bytes()
        assert (m.path/'nv.img').read_bytes() == medium
        assert lab.m.nv(m.state) == oracle.digest()
        print('PASS NV catalog',oracle.digest().hex())
        (m.path/'nv.img').write_bytes(dist.media([]))
        with reboot(m) as x:
            assert rig.ui(x)[2] == b'Session ready' and x.u(rig.U+140) == 3
            catalog(x,oracle)
            pa = launch(x,pkg,True)
            second = frame(x,'reopen')
            print('COLD STATE',page_state(x,pa),second)
            assert first == second and page_state(x,pa) == (1,0,0,6,0,0,1)
            verify_rows(x,pa,1)
            close(x)
            catalog(x,oracle)
        assert lab.m.nv(m.state) == oracle.digest()
        print('PASS cold launch with empty distribution media, unchanged NV and catalog')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    ap = argparse.ArgumentParser()
    ap.add_argument('--capture',type=Path)
    args = ap.parse_args()
    if args.capture:
        args.capture.mkdir()
    run(args.capture)
