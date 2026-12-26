"""External R29-B ELF, artifact and root/release Ed25519-oracle checks.

Only Python layout/tooling is used here; executable instructions come from the
literal bytes in layout.py.
"""
import csv, hashlib, importlib.util, os, stat, struct, subprocess as sp, sys
from pathlib import Path
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat,
)
import oracle

R = Path(__file__).resolve().parent
TRANS = R / 'dbes-transition-keyring'
HEX = R / 'dbes-transition-keyring.hex'
EXPECTED_SIZE = 65712
EXPECTED_SHA = '6067747b80f98557d9d7527976591258bd30f4cff319dcdcbe9bda2b82ed6e69'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}


def load_layout():
    spec = importlib.util.spec_from_file_location('_r29b_layout', R / 'layout.py')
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
    ok('deterministic native keyring manager rebuild')
    probes = (layout.STATE_MARKS + layout.KR_MARKS + layout.FAILS)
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
    assert (loads[0][1], loads[0][2], loads[0][3]) == (5, 0, 0x400000)
    assert loads[0][5] == loads[0][6] and loads[0][5] > 0x1000
    assert (loads[1][1], loads[1][3], loads[1][5], loads[1][6]) == (
        6, 0x400000 + loads[1][2], 0xb0, 0xb0)
    assert loads[1][2] % 0x1000 == 0
    assert all((p[1] & 3) != 3 for p in phdrs), 'W+X program header'
    ok('RX/RW loads and no W+X')

    stack = next(p for p in phdrs if p[0] == 0x6474e551)
    assert (stack[1], stack[5], stack[6]) == (6, 0, 0)
    ok('GNU_STACK RW non-executable')
    dynph = next(p for p in phdrs if p[0] == 2)
    relro = next(p for p in phdrs if p[0] == 0x6474e552)
    assert (relro[1], relro[2], relro[3], relro[5]) == (
        4, loads[1][2], loads[1][3], 0xb0)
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

    expected_root = bytes.fromhex(
        '4d6a639f72645cfd8621cf9d0e7c980a0c922e10e14fe41bbb93ab05fc100327')
    assert expected_root == oracle.ROOT_PUBKEY and expected_root in blob
    root_seed_raw = oracle.root_signer().private_bytes(
        Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    assert root_seed_raw not in blob and oracle.ROOT_SEED not in blob
    for name, seed in oracle.RELEASE_SEEDS.items():
        raw = oracle.release_signer(name).private_bytes(
            Encoding.Raw, PrivateFormat.Raw, NoEncryption())
        assert raw not in blob and seed not in blob
        assert oracle.release_public(name) not in blob
    ok('pinned root public key embedded and private seeds absent')

    # Oracle records use the repository directory as a stable synthetic parent
    # identity for pure framing; semantic validation is covered by fixtures.
    parent = R
    entries = [(1, oracle.SLOT_ACTIVE, oracle.release_public('A'))]
    keyring = oracle.keyring_record(parent, 1, entries)
    assert oracle.verify_keyring(keyring)
    ok('independent Ed25519 root oracle accepts valid keyring')
    for label, bad in (
        ('root-body', keyring[:8] + bytes([keyring[8] ^ 1]) + keyring[9:]),
        ('root-signature', keyring[:oracle.KR_BODY] + bytes(64)),
        ('magic', b'PZDBKR02' + keyring[8:]),
        ('length', keyring[:-1]),
    ):
        assert not oracle.verify_keyring(bad), label
    wrong_root = oracle.sign(keyring[:oracle.KR_BODY], oracle._signer(
        b'Project Zero R29-B WRONG LAB ROOT ONLY'))
    assert not oracle.verify_keyring(wrong_root)
    ok('independent root oracle rejects mutations and wrong root')

    cur = struct.pack('<QQQ', 1, 11, 12) + bytes(32)
    state = oracle.state_record(parent, 1, 1, oracle.release_signer('A'),
                                cur, bytes(56))
    assert oracle.verify_state(state, keyring)
    ok('independent release-key oracle accepts active signed state')
    wrong_key = oracle.release_signer('B')
    bad_state = oracle.state_record(parent, 1, 1, wrong_key, cur, bytes(56))
    assert not oracle.verify_state(bad_state, keyring)
    revoked = oracle.keyring_record(parent, 2, [
        (1, oracle.SLOT_REVOKED, oracle.release_public('A'))])
    assert not oracle.verify_state(state, revoked)
    unlisted = oracle.keyring_record(parent, 2, [
        (2, oracle.SLOT_ACTIVE, oracle.release_public('B'))])
    assert not oracle.verify_state(state, unlisted)
    wrong_id = oracle.state_record(parent, 1, 2, oracle.release_signer('A'),
                                   cur, bytes(56))
    assert not oracle.verify_state(wrong_id, keyring)
    ok('independent release oracle rejects wrong/revoked/unknown key')

    with Path(dest).open('w', newline='') as f:
        csv.writer(f).writerows([('case', 'result'), *rows])
    print(f'{len(rows)} root-signed keyring artifact/ELF/oracle checks passed')


if __name__ == '__main__':
    main(sys.argv[1])
