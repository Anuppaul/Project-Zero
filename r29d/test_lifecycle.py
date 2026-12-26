"""External functional lifecycle smoke for anchored root-signed keyring v6 states."""
import csv, importlib.util, os, struct, subprocess as sp, sys, tempfile
from pathlib import Path
import oracle
from oracle import sign, ROOT_PUBKEY

R29 = Path(__file__).resolve().parent
ROOT = R29.parent


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = load('r28e/catalog.py', '_r29d_catalog')
V = load('r28e/verify_release.py', '_r29d_release')
check_archive, check_tree = V.check_archive, V.check_tree
A = C.A
TRANS = R29 / 'dbes-transition-keyring'
STATE = ".pz-dbes-active-v1"
KEYRING = ".pz-dbes-keyring-v1"
ANCHOR = ".pz-dbes-anchor-v1"
VERSION = b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n"
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}


def main(dest):
    rows = []

    def ok(label):
        rows.append((label, "PASS"))

    def deploy(parent, exe, cmd, data=b''):
        fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            assert fd == 3
            p = sp.run([exe, cmd], input=data, pass_fds=(fd,), capture_output=True,
                       env=ENV, timeout=35)
            assert p.returncode == 0 and not p.stderr, (cmd, p)
            return p.stdout
        finally:
            os.close(fd)

    def publish(parent, exe, profile):
        assert deploy(parent, exe, "stage", profile.bundle()[0]).startswith(b"STAGED ")
        assert deploy(parent, exe, "publish").startswith(b"PUBLISHED ")
        assert deploy(parent, exe, "inspect").startswith(b"OBSERVED_PUBLISHED ")
        ok("stage/publish/inspect " + profile.DEST)

    with tempfile.TemporaryDirectory() as td:
        parent = Path(td) / "parent"
        parent.mkdir(mode=0o700)
        anchor = Path(td) / "anchor"
        anchor.mkdir(mode=0o700)
        profiles = {1: C.A, 2: C}

        def slot(v):
            if v == 0:
                return struct.pack("<Q", 0) + bytes(16) + bytes(32)
            profile = profiles[v]
            st = (parent / profile.DEST).stat()
            return (struct.pack("<Q", v) + struct.pack("<QQ", st.st_dev, st.st_ino) +
                    bytes.fromhex(profile.CHASH))

        def rec(gen, current, previous, key_id, key):
            body = oracle.state_body(parent, gen, key_id,
                                     slot(current), slot(previous))
            return sign(body, oracle.release_signer(key))

        def keyring(gen, entries):
            return oracle.keyring_record(parent, anchor, gen, [
                (ident, status, oracle.release_public(key))
                for ident, status, key in entries])

        seq = 0
        kr_cur = None
        st_cur = None

        def next_anchor(kr_rec, st_rec=None):
            nonlocal seq
            seq += 1
            return oracle.anchor_record(parent, anchor, seq, kr_rec,
                                        state=st_rec)

        def state_req(st_rec):
            return st_rec + next_anchor(kr_cur, st_rec)

        def kbundle(gen, entries):
            nonlocal kr_cur, st_cur
            kr = keyring(gen, entries)
            an = next_anchor(kr, None)
            kr_cur, st_cur = kr, None
            return kr, an

        def ubundle(gen, entries):
            nonlocal kr_cur
            kr = keyring(gen, entries)
            an = next_anchor(kr, st_cur)
            kr_cur = kr
            return kr, an

        def run(cmd, data=b'', want=None, exe=TRANS, code=0):
            fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
            ad = os.open(anchor, os.O_RDONLY | os.O_DIRECTORY)
            try:
                assert (fd, ad) == (3, 4), (fd, ad)
                p = sp.run([exe, cmd], input=data, pass_fds=(fd, ad),
                           capture_output=True, env=ENV, timeout=35)
                assert p.returncode == code and p.stderr == b"" and (
                    want is None or p.stdout == want), (
                        cmd, p.returncode, p.stdout[:80], p.stderr)
                return p.stdout
            finally:
                os.close(ad)
                os.close(fd)

        publish(parent, ROOT / "r28b/dbes-deploy", C.A)
        publish(parent, C.R / "dbes-deploy-rc2", C)
        assert ROOT_PUBKEY in TRANS.read_bytes()
        f, d, _ = check_archive(C.bundle()[0], C.CHASH)
        check_tree(parent / C.DEST, f, d)
        ok("native published RC2 exact tree")

        run("status", want=b"EMPTY\n")
        run("keyring-status", want=b"EMPTY\n")
        run("anchor-status", want=b"EMPTY\n")
        ok("fresh state, keyring and anchor absent")
        run("activate", rec(1, 1, 0, 1, 'A'), want=b"", code=1)
        ok("activate-refused-before-bootstrap")

        kr1, an1 = kbundle(1, [(1, oracle.SLOT_ACTIVE, 'A')])
        run("keyring-bootstrap", kr1 + an1, kr1)
        run("keyring-status", want=kr1)
        run("anchor-status", want=an1)
        assert (parent / KEYRING).stat().st_size == oracle.KR_N
        assert (anchor / ANCHOR).stat().st_size == oracle.AN_N
        ok("root-signed keyring and external anchor bootstrap")
        run("status", want=b"EMPTY\n")
        ok("empty state after bootstrap")

        one = rec(1, 1, 0, 1, 'A')
        req = state_req(one)
        run("activate", req, one)
        st_cur = one
        ok("actual RC1 signed activation")
        run("status", want=one)
        ok("signed state status")

        two = rec(2, 2, 1, 1, 'A')
        req = state_req(two)
        run("upgrade", req, two)
        st_cur = two
        run("status", want=two)
        ok("RC1 to RC2 signed upgrade")
        run("core-version", want=VERSION)
        ok("RC2 active Core version")
        root = parent / C.DEST
        run("core-build", (root / "r25g/fixtures/forward.pzir").read_bytes(),
            (root / "r25g/fixtures/streamdigest-v2.elf").read_bytes())
        ok("RC2 active Core build")
        run("core-catalog", want=(root / "r25g/manifest.json").read_bytes())
        ok("RC2 active Core catalog")
        sample = (root / "r27a/fixtures/v2.elf").read_bytes()
        expected = sp.run([str(root / "r25g/pz-core"), "inspect"], input=sample,
                          capture_output=True, env=ENV, check=True).stdout
        run("core-inspect", sample, expected)
        ok("RC2 active Core inspect")

        three = rec(3, 1, 0, 1, 'A')
        req = state_req(three)
        run("rollback", req, three)
        st_cur = three
        run("status", want=three)
        ok("RC2 to RC1 signed rollback")

        kr2, an2 = ubundle(2, [(1, oracle.SLOT_ACTIVE, 'A'),
                               (2, oracle.SLOT_ACTIVE, 'B')])
        run("keyring-update", kr2 + an2, kr2)
        run("keyring-status", want=kr2)
        run("anchor-status", want=an2)
        run("status", want=three)
        ok("rotation adds active release key B and anchored sequence")

        four = rec(4, 2, 1, 2, 'B')
        req = state_req(four)
        run("upgrade", req, four)
        st_cur = four
        run("status", want=four)
        run("core-version", want=VERSION)
        ok("transition signed by rotated key B")

        kr3, an3 = ubundle(3, [(1, oracle.SLOT_REVOKED, 'A'),
                               (2, oracle.SLOT_ACTIVE, 'B')])
        run("keyring-update", kr3 + an3, kr3)
        run("keyring-status", want=kr3)
        run("anchor-status", want=an3)
        run("status", want=four)
        run("core-version", want=VERSION)
        ok("revocation of A preserves state signed by B")
        run("rollback", rec(5, 1, 0, 1, 'A'), want=b'', code=1)
        run("upgrade", rec(5, 1, 0, 1, 'A'), want=b'', code=1)
        ok("revoked A cannot authorize transitions")

        five = rec(5, 1, 0, 2, 'B')
        req = state_req(five)
        run("rollback", req, five)
        st_cur = five
        run("status", want=five)
        run("core-version", want=VERSION)
        ok("RC2 to RC1 signed rollback by B after revocation")

        kr4, an4 = ubundle(4, [(1, oracle.SLOT_REVOKED, 'A'),
                               (2, oracle.SLOT_ACTIVE, 'B'),
                               (3, oracle.SLOT_ACTIVE, 'C')])
        run("keyring-update", kr4 + an4, kr4)
        run("keyring-status", want=kr4)
        run("anchor-status", want=an4)
        run("status", want=five)
        ok("rotation adds active release key C")
        six = rec(6, 0, 0, 3, 'C')
        req = state_req(six)
        run("rollback", req, six)
        st_cur = six
        run("status", want=six)
        ok("deactivation signed by rotated key C")

        seven = rec(7, 2, 0, 3, 'C')
        req = state_req(seven)
        run("activate", req, seven)
        st_cur = seven
        run("status", want=seven)
        run("core-version", want=VERSION)
        ok("direct RC2 activation signed by C")
        eight = rec(8, 0, 0, 3, 'C')
        req = state_req(eight)
        run("rollback", req, eight)
        st_cur = eight
        run("status", want=eight)
        ok("RC2 deactivation signed by C")

        kr5, an5 = ubundle(5, [(1, oracle.SLOT_REVOKED, 'A'),
                               (2, oracle.SLOT_REVOKED, 'B'),
                               (3, oracle.SLOT_ACTIVE, 'C')])
        run("keyring-update", kr5 + an5, kr5)
        run("anchor-status", want=an5)
        run("status", want=eight)
        ok("revocation of B preserves state signed by C")

        kr6, an6 = ubundle(6, [(1, oracle.SLOT_REVOKED, 'A'),
                               (2, oracle.SLOT_REVOKED, 'B'),
                               (3, oracle.SLOT_REVOKED, 'C')])
        run("keyring-update", kr6 + an6, kr6)
        run("keyring-status", want=kr6)
        run("anchor-status", want=an6)
        run("status", want=b"", code=1)
        run("core-version", want=b"", code=1)
        run("activate", rec(9, 2, 0, 3, 'C') + next_anchor(kr_cur, rec(9, 2, 0, 3, 'C')),
            want=b"", code=1)
        ok("all-revoked keyring fails state authority closed while anchor remains")
        check_tree(parent / C.DEST, f, d)
        ok("RC2 release remains exact")

    with Path(dest).open("w", newline="") as f:
        csv.writer(f).writerows([("case", "result"), *rows])
    print(f"{len(rows)} anchored keyring lifecycle functional checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
