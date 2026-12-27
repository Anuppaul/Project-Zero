"""External, same-host lab operator tooling; never a DBES runtime/launcher.

The trust boundary is an exclusive owner-private workspace and a separately
trusted manifest identity. No hostile same-UID writers or power-loss claim.
"""
import contextlib
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import venv

CAP = 64 * 1024 * 1024
HEX = re.compile(r"[0-9a-f]{64}")
DISABLED = "DISABLED"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def private_dir(path):
    s = path.lstat()
    require(stat.S_ISDIR(s.st_mode) and s.st_uid == os.getuid()
            and stat.S_IMODE(s.st_mode) == 0o700, "private directory required")


def regular(path, private=False):
    s = path.lstat()
    require(stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_uid == os.getuid()
            and 0 <= s.st_size <= CAP, "unsafe file")
    if private:
        require(stat.S_IMODE(s.st_mode) == 0o600, "private file mode")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as f:
        before = os.fstat(f.fileno())
        require((s.st_dev, s.st_ino) == (before.st_dev, before.st_ino), "file replaced")
        b = f.read(CAP + 1)
        after = os.fstat(f.fileno())
        require(len(b) == s.st_size and before.st_mtime_ns == after.st_mtime_ns
                and before.st_ctime_ns == after.st_ctime_ns, "file changed")
    return b


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def snapshot(root, private=False):
    if private:
        private_dir(root)
    else:
        require(stat.S_ISDIR(root.lstat().st_mode), "not directory")
    rows = []
    for base, dirs, files in os.walk(root, followlinks=False, onerror=lambda e: (_ for _ in ()).throw(e)):
        for name in sorted(dirs + files):
            p = Path(base) / name
            rel = p.relative_to(root).as_posix()
            require(len(rel) <= 400 and all(re.fullmatch(r"[A-Za-z0-9_.+@ -]+", x)
                    and x not in (".", "..") for x in rel.split("/"))
                    and not rel.endswith((".pth", ".pyc", ".pyo")), "unsafe member")
            s = p.lstat()
            if stat.S_ISDIR(s.st_mode):
                if private:
                    private_dir(p)
                rows.append([rel, "directory", 0o700])
            else:
                b = regular(p, private)
                rows.append([rel, "file", 0o600, len(b), digest(b)])
            require(len(rows) <= 8192, "tree bound")
    return sorted(rows)


def identity(rows):
    return digest(canonical(rows))


def copy_tree(source, dest, expected, source_private=False):
    rows = snapshot(source, source_private)
    require(identity(rows) == expected, "source identity mismatch")
    private_dir(dest)
    require(not list(dest.iterdir()), "destination not empty")
    for row in rows:
        rel, kind, mode, *detail = row
        p = dest / rel
        if kind == "directory":
            p.mkdir(mode=mode)
        else:
            b = regular(source / rel, source_private)
            require(detail == [len(b), digest(b)], "source drift")
            with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode), "wb") as f:
                f.write(b)
                f.flush()
                os.fsync(f.fileno())
    require(identity(snapshot(dest, True)) == expected, "destination mismatch")
    require(identity(snapshot(source, source_private)) == expected, "source drift")


def sync_dir(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def state_write(root, state):
    fd, path = tempfile.mkstemp(prefix=".state-", dir=root)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(canonical(state))
            f.flush()
            os.fsync(f.fileno())
        os.replace(path, root / "state.json")
        sync_dir(root)
    finally:
        if os.path.exists(path):
            os.unlink(path)


class Lab:
    def __init__(self, root, expected):
        require(HEX.fullmatch(expected), "manifest identity")
        self.root = Path(root)
        self.expected = expected
        private_dir(self.root.parent)
        private_dir(self.root)

    @classmethod
    def create(cls, root, expected):
        require(HEX.fullmatch(expected), "manifest identity")
        private_dir(root.parent)
        root.mkdir(mode=0o700)
        (root / "bundle").mkdir(mode=0o700)
        (root / "lock").touch(mode=0o600, exist_ok=False)
        state_write(root, {"epoch": 0, "selected": DISABLED})
        return cls(root, expected)

    @contextlib.contextmanager
    def locked(self):
        private_dir(self.root)
        regular(self.root / "lock", True)
        fd = os.open(self.root / "lock", os.O_RDWR | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)

    def state(self):
        b = regular(self.root / "state.json", True)
        j = json.loads(b)
        require(type(j) is dict and set(j) == {"epoch", "selected"} and
                type(j["epoch"]) is int and 0 <= j["epoch"] < 2**63 and
                j["selected"] in (DISABLED, self.expected) and
                canonical(j) == b, "invalid selection state")
        return j

    def distribute(self, source):
        with self.locked():
            require(self.state() == {"epoch": 0, "selected": DISABLED}, "distribution state")
            copy_tree(source, self.root / "bundle", self.expected)

    def install(self):
        with self.locked():
            require(self.state()["selected"] == DISABLED, "selection must be disabled")
            require(identity(snapshot(self.root / "bundle", True)) == self.expected, "bundle mismatch")
            slot = self.root / "slot"
            slot.mkdir(mode=0o700)  # no reuse or overwrite, partial slot quarantined
            venv.EnvBuilder(with_pip=False, system_site_packages=False, symlinks=True).create(slot / "venv")
            site = self.site()
            site.chmod(0o700)
            copy_tree(self.root / "bundle", site, self.expected, True)
            self.verify()

    def site(self):
        import sys
        return self.root / "slot" / "venv" / "lib" / ("python%d.%d" % sys.version_info[:2]) / "site-packages"

    def verify(self):
        site = self.site()
        for parent in (self.root / "slot", self.root / "slot/venv",
                       self.root / "slot/venv/lib", site.parent):
            private_dir(parent)
        require(identity(snapshot(self.site(), True)) == self.expected, "installed tree mismatch")

    def switch(self, expected_state, target):
        with self.locked():
            current = self.state()
            require(current == expected_state, "stale state")
            require(target in (DISABLED, self.expected) and target != current["selected"]
                    and current["epoch"] < 2**63 - 1, "invalid transition")
            if target != DISABLED:
                self.verify()
            # Disabling remains possible even after installed payload damage.
            new = {"epoch": current["epoch"] + 1, "selected": target}
            state_write(self.root, new)
            require(self.state() == new, "state readback mismatch")
            return new
