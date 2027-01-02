"""External deployment for the signed browser and guest-issued volume records."""
import layout44l
from contextlib import contextmanager
from unittest.mock import patch
import struct
import native44g
import sign44l as issue44
from core44c import rig
from native44g import profile
from extent44l import expanded,unpack,packet
import vm44 as v
from vm44 import (catalog, close, page_state, frame, keypress,
                  audit, IDENT, TITLE, lab, sha)


@contextmanager
def address_bounds():
    # The address record holds 64 bytes with a trailing zero. The painter
    # also clips to its pixel plane. Its old 48-byte cutoff hid the last
    # characters of valid addresses even when room remained.
    paint=native44g.view44d.surface
    def extend():
        raw=paint()
        assert raw.count(bytes.fromhex('ffc1 83f930 0f82'))==1
        return raw.replace(bytes.fromhex('ffc1 83f930 0f82'),bytes.fromhex('ffc1 83f93f 0f82'))
    with patch.object(native44g.view44d,'surface',extend):
        yield

@contextmanager
def machine(files):
    with profile(),expanded(),address_bounds(),patch.object(v,'release',issue44.release),v.machine() as (m,pkg,medium):
        o=rig.Model(m)
        o.gen=1
        o.nv=rig.user_nv(m)
        used=sum(max(1,(len(content)+4095)//4096) for content in files.values())
        if used>16:
            o.execute('grow',size=used+8)
        for name,content in files.items():
            o.execute('put',name.encode(),content)
        yield m,pkg,medium,o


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
    assert info[:5] == (1, IDENT, 12, 2, 24) and info[-1] == TITLE, info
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
    length = struct.unpack_from('<I',pkg,20)[0]
    raw=unpack(pkg)
    n=(len(raw)+4095)//4096
    assert 16<n<=23
    assert all(pa[:8+n]) and not any(pa[8+n:]) and len(set(pa[:8+n]))==8+n
    assert b"".join(x.g.memory(t,4096) for t in pa[8:8+n]) == raw.ljust(n*4096,b'\xcc')
    assert x.g.memory(pa[6],4096) == pkg[65792:69888]
    assert struct.unpack('<4Q', x.g.memory(x.p+audit.b.C+128,32)) == (1,24,length,IDENT)
    gen = audit.b.row(x.g,x.p,2)[0]
    assert struct.unpack('<Q8xQQ', x.g.memory(pa[4],32)) == (gen,2,IDENT)
    assert audit.b.cap(x.g,x.p,2)[:3] == (2,2,gen)
    for i, slot, flags in [(1,4,7),(3,5,7),(20,6,5),(21,7,7)]+[(4+i+(2 if i>=16 else 0),8+i,5) for i in range(n)]:
        entry, = struct.unpack('<Q',x.g.memory(pa[3]+8*i,8))
        assert (entry & ~0x60) == (pa[slot] | flags | (int(slot<8)<<63))
    print('PASS expanded signed RX',len(raw),'bytes from',length,'in',n,'pages, split after 16')
    print('PASS live RX and RO, private RW/NX, UI and network eligibility 24, slot 2 generation',gen)
    x.start()
    lab.private(x,True)
    return pa


