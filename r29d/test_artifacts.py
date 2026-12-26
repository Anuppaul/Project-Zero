"""External R29-D ELF, artifact and anchored root/release Ed25519-oracle checks.

Only Python layout/tooling is used here; executable instructions come from the
literal bytes in layout.py.
"""
import csv, hashlib, importlib.util, os, stat, struct, subprocess as sp, sys, tempfile
from pathlib import Path
from cryptography.hazmat.primitives.serialization import (
    Encoding, NoEncryption, PrivateFormat,
)
import oracle

R = Path(__file__).resolve().parent
TRANS = R / 'dbes-transition-keyring'
HEX = R / 'dbes-transition-keyring.hex'
EXPECTED_SIZE = 69808
EXPECTED_SHA = '7e309f7118d722865ace6f90423417b4781462209ec806ba851554ec7f067af4'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}


def load_layout():
    spec = importlib.util.spec_from_file_location('_r29d_layout', R / 'layout.py')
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
    probes = (layout.STATE_MARKS + layout.KR_MARKS +
              layout.AN_MARKS + layout.SA_MARKS + layout.FAILS)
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

    # Oracle records use disposable repository-local directory pairs as stable
    # synthetic parent/anchor identities for pure framing; semantic validation
    # is covered by fixtures.
    with tempfile.TemporaryDirectory() as td:
        tp = Path(td)
        parent = tp / 'parent'
        anchor = tp / 'anchor'
        parent.mkdir(mode=0o700)
        anchor.mkdir(mode=0o700)
        entries = [(1, oracle.SLOT_ACTIVE, oracle.release_public('A'))]
        keyring = oracle.keyring_record(parent, anchor, 1, entries)
        assert len(keyring) == oracle.KR_N == 304
        assert oracle.KR_BODY == 240 and oracle.KR_SLOT == 48
        assert oracle.verify_keyring(keyring)
        assert keyring[0:8] == b'PZDBKR03'
        assert keyring[240:304] == oracle.sign_root(keyring[:240])[240:]
        ok('independent Ed25519 root oracle accepts valid 304-byte keyring')
        for label, bad in (
            ('body', keyring[:8] + bytes([keyring[8] ^ 1]) + keyring[9:]),
            ('signature', keyring[:oracle.KR_BODY] + bytes(64)),
            ('magic', b'PZDBKR01' + keyring[8:]),
            ('magic-r29c', b'PZDBKR02' + keyring[8:]),
            ('length', keyring[:-1]),
            ('long', keyring + b'x'),
        ):
            assert not oracle.verify_keyring(bad), label
        wrong_root = oracle.sign(keyring[:oracle.KR_BODY], oracle._signer(
            b'Project Zero R29-D WRONG LAB ROOT ONLY'))
        assert not oracle.verify_keyring(wrong_root)
        ok('independent root oracle rejects keyring mutations and wrong root')

        cur = struct.pack('<QQQ', 1, 11, 12) + bytes(32)
        state = oracle.state_record(parent, 1, 1, oracle.release_signer('A'),
                                    cur, bytes(56))
        assert len(state) == oracle.STATE_N == 216
        assert oracle.STATE_BODY == 152 and state[:8] == b'PZDBAC06'
        assert oracle.verify_state(state, keyring)
        for i in range(oracle.STATE_N):
            assert not oracle.verify_state(
                state[:i] + bytes([state[i] ^ 1]) + state[i + 1:], keyring)
        assert not oracle.verify_state(b'PZDBAC05' + state[8:], keyring)
        assert not oracle.verify_state(state[:-1], keyring)
        ok('independent release-key oracle accepts active signed v6 state')

        anchor_rec = oracle.anchor_record(parent, anchor, 1, keyring)
        assert len(anchor_rec) == oracle.AN_N == 192
        assert oracle.AN_BODY == 128
        assert anchor_rec[0:8] == b'PZDBAN02'
        assert anchor_rec[128:192] == oracle.sign_root(anchor_rec[:128])[128:]
        assert oracle.verify_anchor(anchor_rec, keyring)
        state_anchor = oracle.anchor_record(parent, anchor, 2, keyring,
                                            state=state)
        assert len(state_anchor) == oracle.AN_N == 192
        assert oracle.verify_anchor(state_anchor, keyring, state)
        assert not oracle.verify_anchor(state_anchor, keyring)
        # Every byte of the anchor body and signature is root-authenticated.
        for rec, st_arg in ((anchor_rec, None), (state_anchor, state)):
            for i in range(oracle.AN_N):
                bad = rec[:i] + bytes([rec[i] ^ 1]) + rec[i + 1:]
                assert not oracle.verify_anchor(bad, keyring, st_arg)
        ok('independent Ed25519 root oracle accepts valid 192-byte anchors')
        for label, bad in (
            ('magic', b'PZDBAN01' + anchor_rec[8:]),
            ('state-magic', b'PZDBAC05' + state[8:]),
            ('length', anchor_rec[:-1]),
            ('long', anchor_rec + b'x'),
            ('wrong-root', oracle.sign(
                oracle.anchor_body(parent, anchor, 1, keyring),
                oracle._signer(b'Project Zero R29-D WRONG LAB ROOT ONLY'))),
            ('wrong-keyring-hash', oracle.anchor_record(
                parent, anchor, 1,
                oracle.keyring_record(parent, anchor, 2, entries))),
        ):
            assert not oracle.verify_anchor(bad, keyring), label
        for label, bad in (
            ('wrong-state-gen', oracle.anchor_record(
                parent, anchor, 2, keyring, state_generation=2)),
            ('wrong-state-hash', oracle.anchor_record(
                parent, anchor, 2, keyring,
                state_hash=bytes([1]) + bytes(31))),
            ('state-absent-anchor', oracle.anchor_record(
                parent, anchor, 2, keyring)),
        ):
            assert not oracle.verify_anchor(bad, keyring, state), label
        # Positive sequence and state-binding canonicality are manager/oracle
        # semantics; framing/signature/hash are independently authenticated.
        assert oracle.verify_anchor(
            oracle.anchor_record(parent, anchor, 0, keyring), keyring)
        ok('independent root oracle rejects anchor mutations and binding faults')

        wrong_key = oracle.release_signer('B')
        bad_state = oracle.state_record(parent, 1, 1, wrong_key, cur,
                                        bytes(56))
        assert not oracle.verify_state(bad_state, keyring)
        revoked = oracle.keyring_record(parent, anchor, 2, [
            (1, oracle.SLOT_REVOKED, oracle.release_public('A'))])
        assert not oracle.verify_state(state, revoked)
        unlisted = oracle.keyring_record(parent, anchor, 2, [
            (2, oracle.SLOT_ACTIVE, oracle.release_public('B'))])
        assert not oracle.verify_state(state, unlisted)
        wrong_id = oracle.state_record(parent, 1, 2, oracle.release_signer('A'),
                                       cur, bytes(56))
        assert not oracle.verify_state(wrong_id, keyring)
        ok('independent release oracle rejects wrong/revoked/unknown key')

    with Path(dest).open('w', newline='') as f:
        csv.writer(f).writerows([('case', 'result'), *rows])
    print(f'{len(rows)} anchored keyring artifact/ELF/oracle checks passed')


if __name__ == '__main__':
    main(sys.argv[1])
