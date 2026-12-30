#!/usr/bin/env python3
"""Replay the original 13 R30-N consumer recipes against the additive R30-Q catalog.

External layout/test only: recipes contain literal native bytes; pz-sdk-expanded
produces the ELF and pz-core verifies it. No compiler/assembler or runtime rewrite.
"""
import hashlib
import struct
import subprocess
import sys
if not __debug__:
    raise SystemExit('Assertions required')
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT/'r24a'), str(ROOT/'r30next'), str(ROOT/'r30gk'), str(ROOT/'r30f'), str(ROOT)]
from r30next import database, workers, media, display, textinput, card
from r30gk import motion, paint, library, files, net
from r30e import window as navigation
from r30f import window as preferences

OLD_SHA = '533a583a96b2ddd9c1ad4db712ab8097c08befaa50ce3d0955ed6332b384b02d'
NEW_RECORD_SHA = 'b953073896223460ccb92dcb779a1db17dd77b059088003d715db905aac4d85a'

def sha(b):
    return hashlib.sha256(b).digest()

def parse(raw, expected_count):
    magic, version, count, payload, reserved = struct.unpack_from('<8s4I', raw)
    assert (magic, version, count, reserved) == (b'PZCAT01\0', 1, expected_count, 0)
    offset = 24 + count*56
    assert len(raw) == offset + payload
    rows = []
    for i in range(count):
        ident, ver, n, align, mode, res, digest = struct.unpack_from('<6I32s', raw, 24+i*56)
        data = raw[offset:offset+n]
        offset += n
        assert n and len(data) == n and sha(data) == digest and ver and not res
        assert align and not align & (align-1) and mode in (0,1)
        rows.append((ident, ver, data, align, mode))
    assert offset == len(raw) and len(set(r[0] for r in rows)) == len(rows)
    return rows

def packet(raw, rows, code):
    body, relocations, ids = code()
    assert len(ids)==len(set(ids)) and 288 not in ids
    table = {r[0]:r for r in rows}
    descriptors = [(0,0,body,16,0)] + [table[i] for i in ids]
    desc = b''.join(struct.pack('<6I',i,v,len(b),len(b),al,mode)+sha(b)
                    for i,v,b,al,mode in descriptors)
    refs = b''.join(struct.pack('<6I',*r) for r in relocations)
    return b'PZSDK01\0'+struct.pack('<8I',1,len(raw),len(descriptors),len(relocations),0,0,len(body),0)+raw+desc+refs+body

def check_elf(elf):
    assert elf[:7] == bytes.fromhex('7f454c46020101')
    offset = struct.unpack_from('<Q',elf,32)[0]
    step,count = struct.unpack_from('<HH',elf,54)
    assert step==56 and count
    for i in range(count):
        kind, flags = struct.unpack_from('<II',elf,offset+step*i)
        assert kind not in (2,3) and flags&3!=3

def main(kit, additive_catalog):
    kit = Path(kit).resolve()
    old_raw=(kit/'catalogs/expanded.pzc').read_bytes()
    raw=Path(additive_catalog).read_bytes()
    assert sha(old_raw).hex()==OLD_SHA
    old=parse(old_raw,168)
    new=parse(raw,169)
    assert old==new[:168]
    assert new[-1][:2]==(288,1) and new[-1][3:]==(16,0) and sha(new[-1][2]).hex()==NEW_RECORD_SHA
    # Validate all packaged fixture files before use, including selector and core.
    subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'], cwd=kit, check=True)
    modules=[(m.name,m.code) for m in [database,workers,media,display,textinput,card,motion,paint,library,files,net]]
    modules += [('navigation-window', navigation.code), ('preferences-window', preferences.code)]
    assert len(modules)==13
    for name,code in modules:
        expected=(kit/'examples'/name).read_bytes()
        for label,catalog,rows in [('baseline',old_raw,old),('additive',raw,new)]:
            result=subprocess.run([kit/'bin/pz-sdk-expanded',sha(catalog).hex()],input=packet(catalog,rows,code),capture_output=True,timeout=10)
            assert result.returncode==0 and not result.stderr,(name,label,result.returncode,result.stderr)
            assert result.stdout==expected,(name,label,'ELF differs')
            check_elf(result.stdout)
            inspect=subprocess.run([kit/'bin/pz-core','inspect'],input=result.stdout,capture_output=True,timeout=5)
            assert inspect.returncode==0 and not inspect.stderr,(name,label,inspect.returncode,inspect.stderr)
        print(f'PASS {name} {len(expected)} bytes sha256={sha(expected).hex()}')
    print('PASS 13 baseline and 13 additive native links and inspections; all 13 ELFs byte-identical')

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: test_legacy.py KIT_ROOT ADDITIVE_CATALOG')
    main(*sys.argv[1:])
