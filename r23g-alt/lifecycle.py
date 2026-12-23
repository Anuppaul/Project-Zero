"""External laboratory deployment orchestration; no native instruction generation."""
import argparse
import contextlib
import fcntl
import os
from pathlib import Path
import re
import stat
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'r23f'))
import stage as S

ACTIVE = '.pz-active'
PENDING = '.pz-active.pending'
LOCK = '.pz-active.lock'
STAGE = re.compile(r'\.pz-stage-[0-9a-f]{32}', re.ASCII)
MAX_RECORD = 128
Refusal = S.Refusal
require = S.require


def name_ok(name):
    return isinstance(name, str) and STAGE.fullmatch(name) is not None


def encode(pair):
    a, b = pair
    require(name_ok(a) and (b is None or name_ok(b) and b != a), 'invalid active pair')
    return ('PZACT001\n' + a + '\n' + (b or '-') + '\n').encode('ascii')


def decode(raw):
    require(len(raw) <= MAX_RECORD, 'state too large')
    try:
        magic, a, b, end = raw.decode('ascii').split('\n')
    except (UnicodeError, ValueError) as e:
        raise Refusal('invalid state syntax') from e
    pair = (a, None if b == '-' else b)
    require(magic == 'PZACT001' and end == '' and encode(pair) == raw, 'invalid state syntax')
    return pair


def owned(st, pfd):
    require(st.st_uid == os.geteuid() and st.st_dev == os.fstat(pfd).st_dev,
            'owner/device mismatch')


def regular(fd, name, mode, maximum, *, flags=os.O_RDONLY):
    """Trusted stable namespace; type check before nonblocking, nofollow open."""
    st = os.stat(name, dir_fd=fd, follow_symlinks=False)
    owned(st, fd)
    require(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode) == mode
            and st.st_nlink == 1 and st.st_size <= maximum, 'regular file metadata mismatch')
    out = os.open(name, flags | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC, dir_fd=fd)
    try:
        t = os.fstat(out)
        require((t.st_dev,t.st_ino,t.st_mode,t.st_uid,t.st_nlink,t.st_size) ==
                (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_nlink,st.st_size),
                'file identity changed')
        return out
    except BaseException:
        os.close(out)
        raise


def read_bounded(fd, limit):
    data = bytearray()
    while len(data) <= limit:
        chunk = os.read(fd, limit + 1 - len(data))
        if not chunk:
            return bytes(data)
        data.extend(chunk)
    raise Refusal('input exceeds bound')


def directory(fd, name):
    out = os.open(name, S.DIR_FLAGS, dir_fd=fd)
    try:
        st = os.fstat(out)
        owned(st, fd)
        require(stat.S_IMODE(st.st_mode) == 0o700, 'directory mode mismatch')
        return out
    except BaseException:
        os.close(out)
        raise


def exists(fd, name):
    try:
        os.stat(name, dir_fd=fd, follow_symlinks=False)
        return True
    except FileNotFoundError:
        return False


def create_private(fd, name, flags):
    # Single-threaded orchestration: exact mode from the creation syscall, even
    # if killed before a subsequent instruction. Restore caller's umask.
    mask = os.umask(0o077)
    try:
        return os.open(name, flags | os.O_CREAT | os.O_EXCL |
                       os.O_NOFOLLOW | os.O_CLOEXEC, 0o600, dir_fd=fd)
    finally:
        os.umask(mask)


@contextlib.contextmanager
def locked(parent):
    _, pfd = S.parent_fd(parent)
    lock = None
    try:
        try:
            lock = create_private(pfd, LOCK, os.O_RDWR)
        except FileExistsError:
            lock = regular(pfd, LOCK, 0o600, 0, flags=os.O_RDWR)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield pfd
    finally:
        if lock is not None:
            os.close(lock)
        os.close(pfd)


def state(fd):
    if not exists(fd, ACTIVE):
        return None
    f = regular(fd, ACTIVE, 0o600, MAX_RECORD)
    try:
        return decode(read_bounded(f, MAX_RECORD))
    finally:
        os.close(f)


def walk_owned(fd, sync):
    # Called only after exact native verification; no unbounded external tree walk.
    for n in os.listdir(fd):
        st = os.stat(n, dir_fd=fd, follow_symlinks=False)
        if stat.S_ISDIR(st.st_mode):
            child = directory(fd, n)
            try:
                walk_owned(child, sync)
            finally:
                os.close(child)
        else:
            mode = stat.S_IMODE(st.st_mode)
            require(mode in (0o644, 0o755), 'stage file mode mismatch')
            child = regular(fd, n, mode, 4*1024*1024)
            try:
                if sync:
                    os.fsync(child)
            finally:
                os.close(child)
    if sync:
        os.fsync(fd)


def verify_stage(pfd, name, sync=False):
    require(name_ok(name), 'invalid stage name')
    root = directory(pfd, name)
    try:
        require(set(os.listdir(root)) == {'profile','tools'}, 'stage root namespace mismatch')
        tools = directory(root, 'tools')
        try:
            require(set(os.listdir(tools)) == set(S.TOOL_NAMES), 'tool namespace mismatch')
            blobs = []
            for n, i in zip(S.TOOL_NAMES, (2,3)):
                length, _ = S.PINS[i]
                f = regular(tools, n, 0o755, length)
                try:
                    data = read_bounded(f, length)
                    S.pin(data, i)
                    blobs.append(data)
                finally:
                    os.close(f)
            S.check_tools(tools, blobs)
        finally:
            os.close(tools)
        profile = directory(root, 'profile')
        os.close(profile)
        S.verify_profile(root, blobs[0])
        walk_owned(root, sync)
        if sync:
            os.fsync(pfd)
    finally:
        os.close(root)


def noop(_):
    pass


def publish(fd, pair, checkpoint=noop):
    """The sole commit point is replace; pending is never promoted in recovery."""
    data = encode(pair)
    checkpoint('before-pending')
    out = create_private(fd, PENDING, os.O_WRONLY)
    try:
        S.write_all(out, data[:8])
        checkpoint('partial-pending')
        S.write_all(out, data[8:])
        os.fsync(out)
        checkpoint('synced-pending')
    finally:
        os.close(out)
    os.replace(PENDING, ACTIVE, src_dir_fd=fd, dst_dir_fd=fd)
    checkpoint('replaced')
    os.fsync(fd)
    checkpoint('synced-parent')


def operate(parent, command, target=None, checkpoint=noop):
    with locked(parent) as fd:
        old = state(fd)
        pending = exists(fd, PENDING)
        if command == 'recover':
            # Do not discard anything if the committed target is invalid.
            if old:
                verify_stage(fd, old[0])
            if pending:
                f = regular(fd, PENDING, 0o600, MAX_RECORD)
                os.close(f)
                os.unlink(PENDING, dir_fd=fd)
            os.fsync(fd)
            return old
        require(not pending, 'pending transition; explicit recover required')
        if command == 'verify':
            verify_stage(fd, target)
            return None
        if command == 'status':
            if old:
                verify_stage(fd, old[0])
            return old
        if command == 'activate':
            require(name_ok(target) and (old is None or old[0] != target),
                    'invalid or already active target')
            if old:
                verify_stage(fd, old[0])
            verify_stage(fd, target, sync=True)
            new = (target, old[0] if old else None)
        elif command == 'rollback':
            require(old is not None and old[1] is not None, 'no previous stage')
            # A corrupt current instance must not prevent recovery to a valid previous.
            verify_stage(fd, old[1], sync=True)
            new = (old[1], old[0])
        else:
            raise Refusal('unknown operation')
        publish(fd, new, checkpoint)
        return new


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parent')
    parser.add_argument('command', choices=('verify','status','activate','rollback','recover'))
    parser.add_argument('target', nargs='?')
    a = parser.parse_args()
    if (a.command in ('verify','activate')) != (a.target is not None):
        parser.error('exactly verify and activate require a stage name')
    try:
        pair = operate(a.parent, a.command, a.target)
    except (Refusal, OSError, subprocess.SubprocessError, ValueError) as e:
        print(f'lifecycle refused or interrupted: {e}; inspect/recover before retry', file=sys.stderr)
        return 1
    if a.command == 'verify':
        print('verified')
    elif pair:
        sys.stdout.buffer.write(encode(pair))
    else:
        print('inactive')
    return 0


if __name__ == '__main__':
    sys.exit(main())
