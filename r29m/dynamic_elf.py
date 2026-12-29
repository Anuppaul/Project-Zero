"""Frozen R29-D dynamic ELF metadata packing; no instruction synthesis."""
import struct

def dynamic_elf(code, ext_fix):
    base = 0x400000
    page_size = 0x1000
    code_off = page_size
    code_vaddr = base + code_off
    code_end = code_off + len(code)
    rw_off = (code_end + page_size - 1) // page_size * page_size
    rw_vaddr = base + rw_off
    for pos, slot in ext_fix:
        target = rw_vaddr + 8 * slot
        disp = target - (code_vaddr + pos + 4)
        struct.pack_into('<i', code, pos, disp)

    names = b'\0libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0'
    str_off = 0x200
    sym_off = (str_off + len(names) + 7) & ~7
    hash_off = sym_off + 3 * 24
    rela_off = (hash_off + 24 + 7) & ~7
    assert rela_off + 48 <= page_size

    page = bytearray(page_size)
    page[str_off:str_off + len(names)] = names

    def sym(name, info):
        return struct.pack('<IBBHQQ', names.index(name), info, 0, 0, 0, 0)

    syms = bytes(24) + sym(b'sodium_init', 18) + sym(b'crypto_sign_verify_detached', 18)
    page[sym_off:sym_off + len(syms)] = syms
    page[hash_off:hash_off + 24] = struct.pack('<6I', 1, 3, 1, 0, 2, 0)
    rela = (struct.pack('<QQq', rw_vaddr, (1 << 32) | 6, 0) +
            struct.pack('<QQq', rw_vaddr + 8, (2 << 32) | 6, 0))
    page[rela_off:rela_off + 48] = rela

    dyn_vals = [
        (1, 1), (4, base + hash_off), (5, base + str_off),
        (6, base + sym_off), (10, len(names)), (11, 24),
        (7, base + rela_off), (8, 48), (9, 24), (0, 0),
    ]
    dyn = b''.join(struct.pack('<QQ', tag, val) for tag, val in dyn_vals)
    assert len(dyn) == 160
    rw = bytes(16) + dyn

    ident = b'\x7fELF\x02\x01\x01' + b'\0' * 9
    eh = struct.pack('<16sHHIQQQIHHHHHH', ident, 2, 62, 1, code_vaddr,
                     64, 0, 0, 64, 56, 7, 0, 0, 0)
    interp = b'/lib64/ld-linux-x86-64.so.2\0'
    assert len(interp) == 28
    phdrs = [
        (6, 4, 64, base + 64, 7 * 56, 7 * 56, 8),
        (3, 4, 456, base + 456, len(interp), len(interp), 1),
        (1, 5, 0, base, code_end, code_end, 0x1000),
        (1, 6, rw_off, rw_vaddr, len(rw), len(rw), 0x1000),
        (2, 6, rw_off + 16, rw_vaddr + 16, len(dyn), len(dyn), 8),
        (0x6474e552, 4, rw_off, rw_vaddr, len(rw), len(rw), 1),
        (0x6474e551, 6, 0, 0, 0, 0, 16),
    ]
    page[:64] = eh
    off = 64
    for typ, flags, po, pv, pf, pm, al in phdrs:
        page[off:off + 56] = struct.pack('<IIQQQQQQ', typ, flags, po, pv, pv, pf, pm, al)
        off += 56
    assert off == 456
    page[456:456 + len(interp)] = interp

    out = bytearray(page)
    out.extend(code)
    assert len(out) == code_end
    out.extend(bytes(rw_off - len(out)))
    out.extend(rw)
    return bytes(out)

