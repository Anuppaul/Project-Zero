"""External functional lifecycle smoke for signed RC1/RC2 state records."""
import csv, importlib.util, os, struct, subprocess as sp, sys, tempfile
from pathlib import Path
from oracle import sign, PUBKEY

R29 = Path(__file__).resolve().parent
ROOT = R29.parent

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

C = load('r28e/catalog.py', '_r29a_catalog')
V = load('r28e/verify_release.py', '_r29a_release')
check_archive, check_tree = V.check_archive, V.check_tree
A = C.A
TRANS = R29 / 'dbes-transition-pk'
STATE = ".pz-dbes-active-v1"
VERSION = b"Project Zero DBES Core 1.0.0-lab linux-x86_64\n"
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}
TRANS = R29 / 'dbes-transition-pk'


def main(dest):
    rows = []
    def ok(label): rows.append((label, "PASS"))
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
        profiles = {1: C.A, 2: C}
        def slot(v):
            if v == 0:
                return struct.pack("<Q", 0) + bytes(16) + bytes(32)
            profile = profiles[v]
            st = (parent / profile.DEST).stat()
            return (struct.pack("<Q", v) + struct.pack("<QQ", st.st_dev, st.st_ino) +
                    bytes.fromhex(profile.CHASH))
        def record(gen, current, previous=0):
            st = parent.stat()
            cur = slot(current)
            body = (b"PZDBAC03" + struct.pack("<Q", gen) + cur[:8] +
                    struct.pack("<QQ", st.st_dev, st.st_ino) + cur[8:] + slot(previous))
            assert len(body) == 144
            return sign(body)
        def run(cmd, data=b'', want=None, exe=TRANS, code=0):
            fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
            try:
                assert fd == 3
                p = sp.run([exe, cmd], input=data, pass_fds=(fd,), capture_output=True,
                           env=ENV, timeout=35)
                assert p.returncode == code and p.stderr == b"" and (
                    want is None or p.stdout == want), (
                        cmd, p.returncode, p.stdout[:80], p.stderr)
                return p.stdout
            finally:
                os.close(fd)
        publish(parent, ROOT / "r28b/dbes-deploy", C.A)
        publish(parent, C.R / "dbes-deploy-rc2", C)
        assert PUBKEY in TRANS.read_bytes()
        f, d, _ = check_archive(C.bundle()[0], C.CHASH)
        check_tree(parent / C.DEST, f, d)
        ok("native published RC2 exact tree")
        run("status", want=b"EMPTY\n")
        ok("fresh signed state")
        one = record(1, 1)
        run("activate", one, one)
        ok("actual RC1 signed activation")
        run("status", want=one)
        ok("signed state status")
        two = record(2, 2, 1)
        run("upgrade", two, two)
        run("status", want=two)
        ok("RC1 to RC2 signed upgrade")
        run("core-version", want=VERSION)
        ok("RC2 active Core version")
        root = parent / C.DEST
        run("core-build", (root / "r25g/fixtures/forward.pzir").read_bytes(),
            (root / "r25g/fixtures/streamdigest-v2.elf").read_bytes())
        ok("RC2 active Core build")
        three = record(3, 1)
        run("rollback", three, three)
        run("status", want=three)
        ok("RC2 to RC1 signed rollback")
        run("core-version", want=VERSION)
        ok("RC1 restored Core version")
        four = record(4, 0)
        run("rollback", four, four)
        run("status", want=four)
        ok("RC1 signed deactivation")
        five = record(5, 2)
        run("activate", five, five)
        run("status", want=five)
        ok("direct RC2 signed activation")
        run("core-version", want=VERSION)
        ok("direct RC2 Core version")
        six = record(6, 0)
        run("rollback", six, six)
        run("status", want=six)
        ok("RC2 signed deactivation")
        check_tree(parent / C.DEST, f, d)
        ok("RC2 release remains exact")
    with Path(dest).open("w", newline="") as f:
        csv.writer(f).writerows([("case", "result"), *rows])
    print(f"{len(rows)} signed RC2 lifecycle functional checks passed")


if __name__ == "__main__":
    main(sys.argv[1])
