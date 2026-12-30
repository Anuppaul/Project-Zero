"""Native Linux x86-64 refusal tests up to (and excluding) privileged entry."""
import ctypes as C
from pathlib import Path
import struct, sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from verify import (Loaded, Fixtures, desc, readq, writeq, LOAD_ERROR, INVALID,
                    COMPROMISED, TOO_SMALL, ERR)

def case(name, expected=INVALID, called=False, **kw):
    ld=Loaded((HERE/'BOOTX64.EFI').read_bytes(),kw.pop('relocate',True),extra=0x17bf00)
    # Reuse the ABI-checking R31-A GetMemoryMap fixture. An unexpected
    # ExitBootServices call would terminate the test, never produce a pass.
    f=Fixtures(ld,**kw)
    try:
        bs=C.create_string_buffer(240)
        b=C.addressof(bs)
        C.memmove(b,f.bsp,64)
        writeq(f.stp+96,b)
        struct.pack_into('<I',bs,12,kw.get('size',240))
        writeq(b+232,kw.get('exit_ptr',1))
        if kw.get('no_bs'):writeq(f.stp+96,0)
        if kw.get('no_map'):writeq(b+56,0)
        st=f.stp+kw.get('shift',0) if not kw.get('no_st') else 0
        got=ld.run(kw.get('handle',f.handle),st)
        assert got==expected,(name,hex(expected),hex(got))
        assert f.calls==(['map'] if called else []) and not f.errors,(name,f.calls,f.errors)
        assert C.string_at(ld.guard,64)==b'\xa5'*64
        assert C.string_at(ld.report+0x11000,0x17b000)==bytes(0x17b000)
        assert readq(ld.report+104)==readq(ld.report+128)==0
        if expected!=LOAD_ERROR:assert readq(ld.report+72)==expected
    finally:
        f.close()
        ld.close()

def main():
    if not __debug__:raise RuntimeError('assertions required')
    case('missed relocation',LOAD_ERROR,relocate=False)
    bad=[dict(handle=0),dict(no_st=True),dict(shift=1),dict(no_bs=True),
         dict(size=239),dict(exit_ptr=0),dict(no_map=True)]
    for name,off in [('st',0),('st',12),('st',20),('bs',0),('bs',20)]:
        bad.append(dict(mutate=[(name,off,1,'I')]))
    for kw in bad:case(str(kw),**kw)
    for status in [1,TOO_SMALL,ERR|7]:
        case('map error',status,True,map_status=status,used=65537)
    malformed=[dict(used=x) for x in (0,143,65537)]
    malformed.extend(dict(stride=x) for x in (0,32,41,4104))
    malformed.extend(dict(version=x) for x in (0,2))
    maps=[desc(7,0x100000,0),desc(7,0x100001,1),desc(7,0,1<<52),
          desc(7,0xfffffffffffff000,1),desc(7,0x100000,1,virt=0x1001),
          desc(3,0x100000,1)+desc(7,0x100000,1),
          desc(1,0x103000,2)+desc(7,0x100000,4)]
    # A failure at the very last descriptor must leave the stack untouched.
    maps.append(b''.join(desc(7,i*4096,1,stride=64) for i in range(1023))+
                desc(7,0,1,stride=64))
    malformed.extend(dict(raw=b,stride=64 if len(b)==65536 else 48) for b in maps)
    for kw in malformed:case(str(list(kw)),COMPROMISED,True,**kw)
    print('PASS R31-E native relocated PE refusal tests:',1+len(bad)+3+len(malformed),
          'including 64 KiB late overlap, no exit attempts or resident writes')
if __name__=='__main__':main()
