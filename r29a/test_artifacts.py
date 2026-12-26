"""External R29-A ELF, artifact and Ed25519-oracle checks.

Only Python layout/tooling is used here; executable instructions come from the
literal bytes in layout.py.
"""
import csv, hashlib, importlib.util, os, stat, struct, subprocess as sp, sys
from pathlib import Path
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat, PublicFormat,
)
import oracle

R = Path(__file__).resolve().parent
TRANS = R / 'dbes-transition-pk'
HEX = R / 'dbes-transition-pk.hex'
EXPECTED_SIZE = 57520
EXPECTED_SHA = '779c54beaded0593bfc9aedf6a1ada8accc47bd819db7d714f8d2d10d9bfc286'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}


def load_layout():
    spec = importlib.util.spec_from_file_location('_r29a_layout', R / 'layout.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(dest):
    rows = []

    def ok(label):
        rows.append((label, 'PASS'))

    blob = TRANS.read_bytes()
    layout = load_layout()

    rebuilt = [layout.layout(None) for _ in range(2)]
    assert rebuilt[0] == rebuilt[1] == blob, 'non-deterministic native rebuild'
    ok('deterministic native manager rebuild')
    probes = ('created', 'written', 'file-synced', 'before-rename',
              'after-rename', 'after-sync', 'fail-file-sync', 'fail-parent-sync')
    for probe in probes:
        first = layout.layout(probe)
        second = layout.layout(probe)
        assert first == second and first[4:6] == b'\x02\x01', probe
        assert struct.unpack_from('<H', first, 16)[0] == 2, probe
        ok('deterministic probe-layout-' + probe)

    assert len(blob) == EXPECTED_SIZE, len(blob)
    assert hashlib.sha256(blob).hexdigest() == EXPECTED_SHA
    ok('exact manager size and sha256')
    assert HEX.read_text() == blob.hex(' ') + '\n'
    ok('hex file matches binary')
    assert stat.S_IMODE(TRANS.stat().st_mode) == 0o755
    ok('executable mode')

    assert blob[:4] == b'\x7fELF' and blob[4] == 2 and blob[5] == 1 and blob[6] == 1
    (e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags,
     e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum,
     e_shstrndx) = struct.unpack_from('<HHIQQQIHHHHHH', blob, 16)
    assert (e_type, e_machine, e_version, e_entry, e_phoff, e_shoff, e_flags,
            e_ehsize, e_phentsize, e_phnum, e_shentsize, e_shnum,
            e_shstrndx) == (2, 62, 1, 0x401000, 64, 0, 0, 64, 56, 7, 0, 0, 0)
    ok('ELF64 x86-64 executable header')

    phdrs = []
    for i in range(e_phnum):
        typ, flags, off, vaddr, paddr, filesz, memsz, align = struct.unpack_from(
            '<IIQQQQQQ', blob, e_phoff + i * e_phentsize)
        phdrs.append((typ, flags, off, vaddr, paddr, filesz, memsz, align))
    assert [p[0] for p in phdrs] == [6, 3, 1, 1, 2, 0x6474e552, 0x6474e551]
    ok('exact ELF program header layout')

    loads = [p for p in phdrs if p[0] == 1]
    assert len(loads) == 2
    assert (loads[0][1], loads[0][2], loads[0][3], loads[0][5], loads[0][6]) == (
        5, 0, 0x400000, 0xd25f, 0xd25f)
    assert (loads[1][1], loads[1][2], loads[1][3], loads[1][5], loads[1][6]) == (
        6, 0xe000, 0x40e000, 0xb0, 0xb0)
    assert all((p[1] & 3) != 3 for p in phdrs), 'W+X program header'
    ok('RX/RW loads and no W+X')

    stack = next(p for p in phdrs if p[0] == 0x6474e551)
    assert (stack[1], stack[5], stack[6]) == (6, 0, 0)
    ok('GNU_STACK RW non-executable')
    dynph = next(p for p in phdrs if p[0] == 2)
    relro = next(p for p in phdrs if p[0] == 0x6474e552)
    assert (relro[1], relro[2], relro[3], relro[5]) == (
        4, 0xe000, 0x40e000, 0xb0)
    assert relro[2] <= dynph[2] and dynph[2] + dynph[5] <= relro[2] + relro[5]
    ok('GNU_RELRO covers dynamic section')

    interp = next(p for p in phdrs if p[0] == 3)
    interp_bytes = blob[interp[2]:interp[2] + interp[5]]
    assert interp_bytes == b'/lib64/ld-linux-x86-64.so.2\0'
    ok('fixed ELF interpreter')

    dynamic = []
    for off in range(dynph[2], dynph[2] + dynph[5], 16):
        tag, val = struct.unpack_from('<qQ', blob, off)
        dynamic.append((tag, val))
    assert [tag for tag, _ in dynamic] == [1, 4, 5, 6, 10, 11, 7, 8, 9, 0]
    dvals = dict(dynamic)

    def file_offset(vaddr):
        for p in loads:
            if p[3] <= vaddr < p[3] + p[5]:
                return p[2] + vaddr - p[3]
        raise AssertionError(hex(vaddr))

    strtab = file_offset(dvals[5])
    needed = []
    for tag, val in dynamic:
        if tag != 1:
            continue
        start = strtab + val
        end = blob.index(b'\0', start)
        needed.append(blob[start:end])
    assert needed == [b'libsodium.so.23'], needed
    ok('exact direct NEEDED libsodium only')

    ldd = sp.run(['ldd', str(TRANS)], capture_output=True, text=True, env=ENV,
                 timeout=15)
    assert ldd.returncode == 0 and 'not found' not in ldd.stdout, ldd
    assert 'libsodium.so.23 =>' in ldd.stdout and 'libc.so.6 =>' in ldd.stdout
    assert 'ld-linux-x86-64.so.2' in ldd.stdout
    assert 'libcrypto' not in ldd.stdout and 'libssl' not in ldd.stdout
    ok('loader resolves libsodium and glibc only')

    expected_pub = bytes.fromhex(
        '7016dbb47a6bfa41380e6a4c70ed8978b38d8ce7fc36ff227288868ecd00c80e')
    assert expected_pub == oracle.PUBKEY and expected_pub in blob
    private_seed = oracle.signer().private_bytes(
        Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    assert private_seed not in blob and oracle.SEED not in blob
    ok('pinned public key embedded and private seed absent')

    body = oracle.MAGIC + struct.pack('<Q', 1) + bytes(oracle.BODY - 16)
    signed = oracle.sign(body)
    assert oracle.verify(signed)
    ok('independent Ed25519 oracle accepts valid record')
    for label, bad in (
        ('body', signed[:8] + bytes([signed[8] ^ 1]) + signed[9:]),
        ('signature', oracle.sign(body)[:oracle.BODY] + bytes(64)),
        ('magic', b'PZDBAC02' + signed[8:]),
        ('length', signed[:-1]),
    ):
        assert not oracle.verify(bad), label
    wrong = oracle.sign(body, oracle.signer(
        b'Project Zero R29-A WRONG LAB TEST ONLY'))
    assert not oracle.verify(wrong)
    ok('independent Ed25519 oracle rejects mutations and wrong signer')

    with Path(dest).open('w', newline='') as f:
        csv.writer(f).writerows([('case', 'result'), *rows])
    print(f'{len(rows)} signed RC2 artifact/ELF/oracle checks passed')


if __name__ == '__main__':
    main(sys.argv[1])
