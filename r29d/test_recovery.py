"""External failure, interruption and recovery acceptance for anchored v6.

R29-D runs only against disposable local parent and anchor directories. Native
manager/probe bytes come from the literal layout; no compiler or assembler
is used.

The active-Core checks use a kernel Landlock read policy that permits only the
private parent/anchor directories, empty work directory, manager and declared
dynamic runtime libraries/cache while denying procfs and unrelated host files.
They are not a claim of a fresh chroot/user-namespace pass.
"""
import csv, fcntl, hashlib, hmac, importlib.util, os, pathlib, shutil, signal, stat, struct
import subprocess as sp, sys, tempfile, time
import oracle
from oracle import (AN_BODY, AN_MAGIC, AN_N, KR_BODY, KR_MAGIC, KR_N,
                    KR_SLOT_BASE, KR_SLOTS, KR_SLOT, ROOT_PUBKEY, SLOT_ACTIVE,
                    SLOT_EMPTY, SLOT_REVOKED, STATE_BODY, STATE_MAGIC, STATE_N,
                    anchor_body, anchor_record, keyring_body, keyring_record,
                    release_public, release_signer, root_signer, sign,
                    sign_root, state_body, verify_anchor, verify_keyring,
                    verify_state)
from layout import layout as probe_layout

R = pathlib.Path(__file__).resolve().parent
ROOT = R.parent


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


C = _load('r28e/catalog.py', '_r29d_catalog')
R28E = C.R
A = C.A
V1 = C.load('r28a/verify_release.py', '_r29d_v1')
V2 = C.load('r28e/verify_release.py', '_r29d_v2')
R29A_ORACLE = _load('r29a/oracle.py', '_r29d_old_oracle')
R29B_ORACLE = _load('r29b/oracle.py', '_r29d_b_oracle')
R29C_ORACLE = _load('r29c/oracle.py', '_r29d_c_oracle')
TRANS = R / 'dbes-transition-keyring'
OLD_C = ROOT / 'r28c/dbes-activate'
OLD_E = ROOT / 'r28e/dbes-transition'
OLD_A = ROOT / 'r29a/dbes-transition-pk'
OLD_B = ROOT / 'r29b/dbes-transition-keyring'
OLD_R29C = ROOT / 'r29c/dbes-transition-keyring'
STATE = '.pz-dbes-active-v1'
PENDING = '.pz-dbes-active-pending-v1'
KEYRING = '.pz-dbes-keyring-v1'
KPENDING = '.pz-dbes-keyring-pending-v1'
ANCHOR = '.pz-dbes-anchor-v1'
APENDING = '.pz-dbes-anchor-pending-v1'
MAGIC = STATE_MAGIC
MAGIC4, MAGIC3, MAGIC2, MAGIC1 = (b'PZDBAC04', b'PZDBAC03',
                                    b'PZDBAC02', b'PZDBAC01')
N, BODY = STATE_N, STATE_BODY
VERSION = b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}
PROFILES = {1: A, 2: C}
POINTS = ('created', 'written', 'file-synced', 'before-rename',
          'after-rename', 'after-sync')
KR_POINTS = ('keyring-created', 'keyring-written', 'keyring-file-synced',
             'keyring-before-rename', 'keyring-after-rename',
             'keyring-after-sync')
AN_POINTS = ('anchor-created', 'anchor-written', 'anchor-file-synced',
             'anchor-before-rename', 'anchor-after-rename',
             'anchor-after-sync')
SA_POINTS = ('state-anchor-created', 'state-anchor-written',
             'state-anchor-file-synced', 'state-anchor-before-rename',
             'state-anchor-after-rename', 'state-anchor-after-sync')
COMMIT_POINTS = ('after-rename', 'after-sync')
KR_COMMIT_POINTS = ('keyring-after-rename', 'keyring-after-sync')
AN_COMMIT_POINTS = ('anchor-after-rename', 'anchor-after-sync')
FAIL_POINTS = ('fail-file-sync', 'fail-parent-sync',
               'fail-keyring-file-sync', 'fail-keyring-parent-sync',
               'fail-anchor-file-sync', 'fail-anchor-parent-sync',
               'fail-state-anchor-file-sync',
               'fail-state-anchor-parent-sync')
STATE_CMDS = ('activate', 'upgrade', 'rollback')
_AUTO = object()

rows = []


def an_dir(p):
    return p.parent / (p.name + '-anchor')


def mkpair(base, name):
    p = base / name
    a = base / (name + '-anchor')
    p.mkdir(mode=0o700)
    a.mkdir(mode=0o700)
    return p, a


def ok(name):
    rows.append((name, 'PASS'))


def mutate(b, i):
    return b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]


def sealed(key, seals=15):
    fd = os.memfd_create('r29d-old-key', os.MFD_ALLOW_SEALING)
    os.write(fd, key)
    if seals:
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), seals)
    return fd


def is_current_exe(exe):
    path = pathlib.Path(exe)
    return (path.resolve() == TRANS.resolve() or
            path.name.startswith('dbes-transition-keyring-'))


def call_exact(p, cmd, data=b'', want=None, exe=TRANS, pre=None, args=(),
               extra=(), anchor=None):
    ap = an_dir(p) if anchor is None else anchor
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    ad = os.open(ap, os.O_RDONLY | os.O_DIRECTORY)
    fds = (fd, ad, *extra)
    try:
        assert (fd, ad) == (3, 4), (fd, ad)
        r = sp.run([str(exe), cmd, *args], input=data, capture_output=True,
                   pass_fds=fds, env=ENV, preexec_fn=pre, timeout=35)
        if want is None:
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        else:
            assert r.returncode == 0 and r.stdout == want and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        return r
    finally:
        os.close(ad)
        os.close(fd)


def call(p, cmd, data=b'', want=None, exe=TRANS, pre=None, args=(), extra=(),
         anchor=None):
    if cmd in STATE_CMDS and len(data) == N and is_current_exe(exe):
        data = state_request(p, data)
    return call_exact(p, cmd, data, want, exe, pre, args, extra, anchor)


def old_call(p, cmd, key, data=b'', want=None, exe=OLD_E, seals=15):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    k = sealed(key, seals)
    try:
        assert (fd, k) == (3, 4), (fd, k)
        r = sp.run([str(exe), cmd], input=data, capture_output=True,
                   pass_fds=(3, 4), env=ENV, timeout=35)
        if want is None:
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        else:
            assert r.returncode == 0 and r.stdout == want and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        return r
    finally:
        os.close(k)
        os.close(fd)


def call_with_extra_key(p, key, cmd, data=b'', want=None):
    if cmd in STATE_CMDS and len(data) == N and is_current_exe(TRANS):
        data = state_request(p, data)
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    ad = os.open(an_dir(p), os.O_RDONLY | os.O_DIRECTORY)
    k = sealed(key)
    try:
        assert (fd, ad, k) == (3, 4, 5), (fd, ad, k)
        r = sp.run([str(TRANS), cmd], input=data, capture_output=True,
                   pass_fds=(3, 4, 5), env=ENV, timeout=35)
        if want is None:
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        else:
            assert r.returncode == 0 and r.stdout == want and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:120])
        return r
    finally:
        os.close(k)
        os.close(ad)
        os.close(fd)


def deploy(parent, exe, cmd, data=b''):
    fd = os.open(parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        assert fd == 3
        r = sp.run([str(exe), cmd], input=data, capture_output=True,
                   pass_fds=(3,), env=ENV, timeout=35)
        assert r.returncode == 0 and not r.stderr, (cmd, r.returncode, r.stderr)
        return r.stdout
    finally:
        os.close(fd)


def publish(parent, profile):
    assert deploy(parent, ROOT / 'r28b/dbes-deploy', 'stage',
                  profile.bundle()[0]).startswith(b'STAGED ')
    assert deploy(parent, ROOT / 'r28b/dbes-deploy', 'publish').startswith(b'PUBLISHED ')
    assert deploy(parent, ROOT / 'r28b/dbes-deploy', 'inspect').startswith(b'OBSERVED_PUBLISHED ')


def publish_rc2(parent):
    exe = R28E / 'dbes-deploy-rc2'
    assert deploy(parent, exe, 'stage', C.bundle()[0]).startswith(b'STAGED ')
    assert deploy(parent, exe, 'publish').startswith(b'PUBLISHED ')
    assert deploy(parent, exe, 'inspect').startswith(b'OBSERVED_PUBLISHED ')


def profile_slot(p, version):
    if version == 0:
        return struct.pack('<QQQ', 0, 0, 0) + bytes(32)
    profile = PROFILES[version]
    st = (p / profile.DEST).stat()
    return struct.pack('<QQQ', version, st.st_dev, st.st_ino) + bytes.fromhex(profile.CHASH)


def body_v4(p, gen, key_id, current, previous=0, magic=MAGIC,
            pdev=None, pino=None):
    st = p.stat()
    pdev = st.st_dev if pdev is None else pdev
    pino = st.st_ino if pino is None else pino
    cur = profile_slot(p, current)
    prev = profile_slot(p, previous)
    body = (magic + struct.pack('<QQ', gen, key_id) + cur[:8] +
            struct.pack('<QQ', pdev, pino) + cur[8:] + prev)
    assert len(body) == BODY, len(body)
    return body


def record(p, gen, current, previous=0, key_id=1, key='A', **kw):
    signer = release_signer(key) if isinstance(key, str) else key
    return sign(body_v4(p, gen, key_id, current, previous, **kw), signer)


def kr(p, gen, entries, **kw):
    return keyring_record(p, an_dir(p), gen, entries, **kw)


def current_state_bytes(p):
    q = p / STATE
    try:
        data = q.read_bytes()
    except (FileNotFoundError, IsADirectoryError):
        return None
    return data if len(data) == N else None


def anchor_sequences(p):
    out = []
    for path in (an_dir(p) / ANCHOR, an_dir(p) / APENDING):
        try:
            data = path.read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            continue
        if len(data) == AN_N:
            out.append(struct.unpack_from('<Q', data, 8)[0])
    return out


def next_anchor_seq(p):
    return max(anchor_sequences(p), default=0) + 1


def an(p, seq, kr_rec, state=_AUTO, **kw):
    if seq is None:
        seq = next_anchor_seq(p)
    if state is _AUTO:
        state = current_state_bytes(p)
    return anchor_record(p, an_dir(p), seq, kr_rec, state=state, **kw)


def kreq(p, gen, entries, seq=None, **kw):
    k = kr(p, gen, entries, **kw)
    return k + an(p, gen if seq is None else seq, k, state=None)


def state_request(p, tok):
    qk = p / KEYRING
    if not qk.is_file():
        return tok
    try:
        kr_rec = qk.read_bytes()
    except OSError:
        return tok
    if len(kr_rec) != KR_N:
        return tok
    try:
        return tok + oracle.anchor_record(
            p, an_dir(p), next_anchor_seq(p), kr_rec, state=tok)
    except (ValueError, AssertionError):
        return tok


def _snap_entry(q):
    try:
        st = q.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISREG(st.st_mode):
        return ('reg', stat.S_IMODE(st.st_mode), st.st_ino,
                st.st_nlink, st.st_size, q.read_bytes())
    if stat.S_ISLNK(st.st_mode):
        return ('lnk', os.readlink(q))
    if stat.S_ISDIR(st.st_mode):
        return ('dir', stat.S_IMODE(st.st_mode))
    return ('other', stat.S_IFMT(st.st_mode))


def snapshot(p):
    out = {}
    for name in (STATE, PENDING, KEYRING, KPENDING):
        out[name] = _snap_entry(p / name)
    a = an_dir(p)
    for name in (ANCHOR, APENDING):
        out['A:' + name] = _snap_entry(a / name)
    return out


def remove_path(q):
    if q.is_symlink() or q.is_file():
        q.unlink()
    elif q.is_dir():
        shutil.rmtree(q)


def write_state(p, data, mode=0o600):
    q = p / STATE
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def write_pending(p, data, mode=0o600):
    q = p / PENDING
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def write_keyring_file(p, data, mode=0o600):
    q = p / KEYRING
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def write_kpending(p, data, mode=0o600):
    q = p / KPENDING
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def write_anchor_file(p, data, mode=0o600):
    q = an_dir(p) / ANCHOR
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def write_apending(p, data, mode=0o600):
    q = an_dir(p) / APENDING
    remove_path(q)
    q.write_bytes(data)
    q.chmod(mode)


def verify_trees(p, tag):
    for v in (1, 2):
        prof = PROFILES[v]
        z = V1 if v == 1 else V2
        f, d, _ = z.check_archive(prof.bundle()[0], prof.CHASH)
        z.check_tree(p / prof.DEST, f, d)
    ok('exact-trees-' + tag)


def deny(*nums):
    import ctypes as CT

    class SFilter(CT.Structure):
        _fields_ = [('code', CT.c_ushort), ('jt', CT.c_ubyte),
                    ('jf', CT.c_ubyte), ('k', CT.c_uint32)]

    class SProg(CT.Structure):
        _fields_ = [('len', CT.c_ushort), ('filter', CT.POINTER(SFilter))]

    ins = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xc000003e),
           (0x06, 0, 0, 0x00050001), (0x20, 0, 0, 0)]
    for n in nums:
        ins += [(0x15, 0, 1, n), (0x06, 0, 0, 0x00050001)]
    ins.append((0x06, 0, 0, 0x7fff0000))
    arr = (SFilter * len(ins))(*(SFilter(*x) for x in ins))
    prog = SProg(len(ins), arr)
    lib = CT.CDLL(None)
    if lib.prctl(38, 1, 0, 0, 0) or lib.prctl(22, 2, CT.byref(prog), 0, 0):
        os._exit(77)


def stopped(p, exe, cmd, data):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    ad = os.open(an_dir(p), os.O_RDONLY | os.O_DIRECTORY)
    assert (fd, ad) == (3, 4), (fd, ad)
    try:
        with tempfile.TemporaryFile() as inp:
            inp.write(data)
            inp.seek(0)
            child = sp.Popen([str(exe), cmd], stdin=inp, stdout=sp.PIPE,
                             stderr=sp.PIPE, pass_fds=(3, 4), env=ENV)
            try:
                end = time.monotonic() + 20
                while time.monotonic() < end:
                    pid, st = os.waitpid(child.pid, os.WUNTRACED | os.WNOHANG)
                    if pid:
                        assert os.WIFSTOPPED(st), (cmd, st)
                        break
                    time.sleep(.002)
                else:
                    raise AssertionError(('probe not stopped', cmd))
                r = sp.run([str(TRANS), 'status'], pass_fds=(3, 4),
                           capture_output=True, env=ENV, timeout=5)
                assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                    'lock contention', r.returncode, r.stdout, r.stderr)
                child.kill()
                assert child.wait(timeout=5) == -signal.SIGKILL
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
                child.stdout.close()
                child.stderr.close()
    finally:
        os.close(ad)
        os.close(fd)


WRAP_LL = r'''
import os,sys,ctypes,struct
libc=ctypes.CDLL(None,use_errno=True)
handled=(1<<1)|(1<<2)|(1<<3)|(1<<4)|(1<<5)|(1<<7)|(1<<8)|(1<<12)
attr=(ctypes.c_uint64*3)(handled,0,0)
rs=libc.syscall(444,attr,ctypes.sizeof(attr),0)
if rs<0: print('landlock create',ctypes.get_errno(),file=sys.stderr);sys.exit(90)
def add(fd,mask):
    buf=ctypes.create_string_buffer(struct.pack('<Qi',mask,fd))
    if libc.syscall(445,rs,1,buf,0)<0:
        print('landlock add',ctypes.get_errno(),file=sys.stderr);sys.exit(91)
pf=os.open(os.environ['LL_PARENT'],os.O_RDONLY|os.O_DIRECTORY);add(pf,handled)
afd=os.open(os.environ['LL_ANCHOR'],os.O_RDONLY|os.O_DIRECTORY);add(afd,handled)
wf=os.open(os.environ['LL_WORK'],os.O_RDONLY|os.O_DIRECTORY);add(wf,handled)
mf=os.open(os.environ['LL_MANAGER'],os.O_RDONLY);add(mf,1<<2)
for path in os.environ['LL_ALLOW'].split(':'):
    af=os.open(path,os.O_RDONLY);add(af,1<<2);os.close(af)
if libc.prctl(38,1,0,0,0): print('nnp',ctypes.get_errno(),file=sys.stderr);sys.exit(92)
if libc.syscall(446,rs,0)<0: print('landlock restrict',ctypes.get_errno(),file=sys.stderr);sys.exit(92)
os.close(rs);os.close(pf);os.close(afd);os.close(wf);os.close(mf)
def denied(path):
    try:
        fd=os.open(path,os.O_RDONLY);os.close(fd);return False
    except OSError as e:return e.errno==13
if not denied('/proc/self/status'): print('proc accessible',file=sys.stderr);sys.exit(93)
if not denied('/etc/hostname'): print('unrelated path accessible',file=sys.stderr);sys.exit(94)
os.execv(os.environ['LL_MANAGER'],[os.environ['LL_MANAGER'],sys.argv[1]])
'''


def landlock_call(p, cmd, work, data=b'', want=None):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    ad = os.open(an_dir(p), os.O_RDONLY | os.O_DIRECTORY)
    assert (fd, ad) == (3, 4), (fd, ad)
    try:
        allow = (getattr(landlock_call, 'allow', None) or
                 '/etc/ld.so.cache:'
                 '/usr/lib/x86_64-linux-gnu/libsodium.so.23.3.0:'
                 '/usr/lib/x86_64-linux-gnu/libc.so.6:'
                 '/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2')
        env = {'PATH': ENV['PATH'], 'LL_PARENT': str(p),
               'LL_ANCHOR': str(an_dir(p)), 'LL_WORK': str(work),
               'LL_MANAGER': str(TRANS), 'LL_ALLOW': allow}
        r = sp.run(['/usr/bin/python3', '-I', '-S', '-c', WRAP_LL, cmd],
                   input=data, capture_output=True, pass_fds=(3, 4), env=env,
                   cwd=str(work), timeout=35)
        if want is None:
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:200])
        else:
            assert r.returncode == 0 and r.stdout == want and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:200])
        return r
    finally:
        os.close(ad)
        os.close(fd)


def landlock_checks(p, version, work, prefix):
    work.mkdir(mode=0o700)
    root = p / PROFILES[version].DEST
    sample = (root / 'r27a/fixtures/v2.elf').read_bytes()
    expected = sp.run([str(root / 'r25g/pz-core'), 'inspect'], input=sample,
                      capture_output=True, env=ENV, check=True).stdout
    for cmd, data, want in (
        ('core-version', b'', VERSION),
        ('core-catalog', b'', (root / 'r25g/manifest.json').read_bytes()),
        ('core-build', (root / 'r25g/fixtures/forward.pzir').read_bytes(),
         (root / 'r25g/fixtures/streamdigest-v2.elf').read_bytes()),
        ('core-inspect', sample, expected),
    ):
        landlock_call(p, cmd, work, data, want)
        ok(f'{prefix}-v{version}-landlock-noproc-{cmd}')
    assert not list(work.iterdir())
    ok(f'{prefix}-v{version}-landlock-noproc-policy')


def core_checks(p, version, prefix='core'):
    root = p / PROFILES[version].DEST
    call(p, 'core-version', want=VERSION)
    ok(f'{prefix}-v{version}-version')
    call(p, 'core-catalog', want=(root / 'r25g/manifest.json').read_bytes())
    ok(f'{prefix}-v{version}-catalog')
    call(p, 'core-build', (root / 'r25g/fixtures/forward.pzir').read_bytes(),
         (root / 'r25g/fixtures/streamdigest-v2.elf').read_bytes())
    ok(f'{prefix}-v{version}-build')
    sample = (root / 'r27a/fixtures/v2.elf').read_bytes()
    expected = sp.run([str(root / 'r25g/pz-core'), 'inspect'], input=sample,
                      capture_output=True, env=ENV, check=True).stdout
    call(p, 'core-inspect', sample, expected)
    ok(f'{prefix}-v{version}-inspect')


def active_tree_faults(p, version, tag):
    z = V1 if version == 1 else V2
    prof = PROFILES[version]
    f, d, _ = z.check_archive(prof.bundle()[0], prof.CHASH)
    root = p / prof.DEST
    tok = (p / STATE).read_bytes()

    def refuses(label):
        before = snapshot(p)
        call(p, 'status', want=None)
        call(p, 'core-version', want=None)
        assert snapshot(p) == before
        ok(f'active-tree-{tag}-{label}')

    rel = 'r25g/fixtures/forward.pzir'
    path = root / rel
    orig = path.read_bytes()
    mode = stat.S_IMODE(path.stat().st_mode)
    path.write_bytes(mutate(orig, 0))
    refuses('content')
    path.write_bytes(orig)
    path.chmod(mode)
    path.chmod(0o600)
    refuses('file-mode')
    path.chmod(mode)
    dpath = root / 'r25g/fixtures'
    dmode = stat.S_IMODE(dpath.stat().st_mode)
    dpath.chmod(0o700)
    refuses('dir-mode')
    dpath.chmod(dmode)
    path.unlink()
    path.symlink_to('/dev/null')
    refuses('symlink')
    path.unlink()
    path.write_bytes(orig)
    path.chmod(mode)
    path.unlink()
    refuses('missing')
    path.write_bytes(orig)
    path.chmod(mode)
    extra = root / 'extra-active-file'
    extra.write_bytes(b'x')
    extra.chmod(0o600)
    refuses('extra')
    extra.unlink()
    call(p, 'status', want=tok)
    ok(f'active-tree-{tag}-restored')


def snapshot_state(snap):
    v = snap[STATE]
    assert v is not None and v[0] == 'reg'
    return v[5]


def raw_kr_body(p, gen, slots, magic=KR_MAGIC, pdev=None, pino=None,
                adev=None, aino=None):
    st = p.stat()
    ast = an_dir(p).stat()
    pdev = st.st_dev if pdev is None else pdev
    pino = st.st_ino if pino is None else pino
    adev = ast.st_dev if adev is None else adev
    aino = ast.st_ino if aino is None else aino
    body = magic + struct.pack('<QQQQQ', gen, pdev, pino, adev, aino)
    slots = list(slots)
    assert len(slots) <= KR_SLOTS, len(slots)
    slots += [(0, SLOT_EMPTY, bytes(32))] * (KR_SLOTS - len(slots))
    for ident, status, pub in slots:
        assert len(pub) == 32
        body += struct.pack('<QQ', ident, status) + pub
    assert len(body) == KR_BODY, len(body)
    return body


def raw_an_body(p, seq, kr_rec, magic=AN_MAGIC, pdev=None, pino=None,
                adev=None, aino=None, kgen=None, khash=None, state=_AUTO,
                sgen=None, shash=None):
    st = p.stat()
    ast = an_dir(p).stat()
    pdev = st.st_dev if pdev is None else pdev
    pino = st.st_ino if pino is None else pino
    adev = ast.st_dev if adev is None else adev
    aino = ast.st_ino if aino is None else aino
    kgen = struct.unpack_from('<Q', kr_rec, 8)[0] if kgen is None else kgen
    khash = hashlib.sha256(kr_rec).digest() if khash is None else khash
    if state is _AUTO:
        state = current_state_bytes(p)
    if state is not None:
        if len(state) != N:
            raise ValueError('state length')
        if sgen is None:
            sgen = struct.unpack_from('<Q', state, 8)[0]
        if shash is None:
            shash = hashlib.sha256(state).digest()
    else:
        sgen = 0 if sgen is None else sgen
        shash = bytes(32) if shash is None else shash
    body = (magic + struct.pack('<QQQQQ', seq, pdev, pino, adev, aino) +
            struct.pack('<Q', kgen) + khash +
            struct.pack('<Q', sgen) + shash)
    assert len(body) == AN_BODY, len(body)
    return body



def lock_contention(p, target, tag):
    prog = (
        "import fcntl,os,sys,time\n"
        "fd=os.open(sys.argv[1],os.O_RDONLY|os.O_DIRECTORY)\n"
        "fcntl.flock(fd,fcntl.LOCK_EX)\n"
        "os.write(1,b'1')\n"
        "time.sleep(30)\n")
    holder = sp.Popen(['/usr/bin/python3', '-I', '-S', '-c', prog,
                       str(target)], stdout=sp.PIPE, stderr=sp.PIPE,
                      env=ENV)
    try:
        assert holder.stdout.read(1) == b'1'
        holder.stdout.close()
        holder.stderr.close()
        holder.stdout = holder.stderr = None
        call(p, 'status', want=None)
        ok('lock-contended-' + tag)
    finally:
        holder.kill()
        holder.wait(timeout=5)
        if holder.stdout:
            holder.stdout.close()
        if holder.stderr:
            holder.stderr.close()

def main(dest):
    with tempfile.TemporaryDirectory() as td:
        base = pathlib.Path(td)
        p, _ = mkpair(base, 'parent')
        publish(p, A)
        publish_rc2(p)
        verify_trees(p, 'published')

        pubA, pubB, pubC = (release_public(x) for x in ('A', 'B', 'C'))
        zero32 = bytes(32)
        empty_slot = (0, SLOT_EMPTY, zero32)

        call(p, 'status', want=b'EMPTY\n')
        call(p, 'keyring-status', want=b'EMPTY\n')
        call(p, 'anchor-status', want=b'EMPTY\n')
        ok('fresh-state-keyring-and-anchor-absent')
        for cmd in ('core-version', 'core-catalog', 'core-build', 'core-inspect'):
            call(p, cmd, b'', want=None)
        ok('inactive-core-refused')
        call(p, 'rollback', record(p, 1, 0, 0), want=None)
        ok('empty-rollback-refused')
        p.chmod(0o755)
        call(p, 'status', want=None)
        call(p, 'keyring-status', want=None)
        call(p, 'anchor-status', want=None)
        p.chmod(0o700)
        an_dir(p).chmod(0o755)
        call(p, 'status', want=None)
        call(p, 'keyring-status', want=None)
        call(p, 'anchor-status', want=None)
        an_dir(p).chmod(0o700)
        ok('private-parent-and-anchor-mode')
        call(p, 'not-a-command', want=None)
        call(p, 'status', args=('extra',), want=None)
        call(p, 'keyring-status', args=('extra',), want=None)
        call(p, 'anchor-status', args=('extra',), want=None)
        ok('command-arity')
        # Parent FD3 and anchor FD4 must be distinct private directories.
        same_dir = base / 'same-dir'
        same_dir.mkdir(mode=0o700)
        d1 = os.open(same_dir, os.O_RDONLY | os.O_DIRECTORY)
        d2 = os.open(same_dir, os.O_RDONLY | os.O_DIRECTORY)
        try:
            assert (d1, d2) == (3, 4), (d1, d2)
            r = sp.run([str(TRANS), 'status'], capture_output=True,
                       pass_fds=(3, 4), env=ENV, timeout=35)
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b''
        finally:
            os.close(d2)
            os.close(d1)
        ok('parent-anchor-identity-distinct')

        bump = b'Project Zero R29-B WRONG LAB ROOT ONLY'
        wrong_root_signer = oracle._signer(bump)
        kr1 = kr(p, 1, [(1, SLOT_ACTIVE, pubA)])
        an1 = an(p, 1, kr1)
        assert verify_keyring(kr1) and verify_anchor(an1, kr1)
        kr1_body = keyring_body(p, an_dir(p), 1, [(1, SLOT_ACTIVE, pubA)])
        an1_body = anchor_body(p, an_dir(p), 1, kr1)
        before = snapshot(p)
        for label, req in (
            ('keyring-wrong-root', sign(kr1_body, wrong_root_signer) + an1),
            ('keyring-release', sign(kr1_body, release_signer('A')) + an1),
            ('anchor-wrong-root', kr1 + sign(an1_body, wrong_root_signer)),
            ('anchor-release', kr1 + sign(an1_body, release_signer('A'))),
            ('both-wrong-root', sign(kr1_body, wrong_root_signer) +
             sign(an1_body, wrong_root_signer)),
        ):
            call(p, 'keyring-bootstrap', req, want=None)
            assert snapshot(p) == before
        ok('keyring-bootstrap-wrong-root-and-release-signer')
        call(p, 'keyring-status', want=b'EMPTY\n')
        call(p, 'anchor-status', want=b'EMPTY\n')
        ok('missing-keyring-and-anchor-is-not-an-error')

        for i in range(KR_N):
            before = snapshot(p)
            call(p, 'keyring-bootstrap', mutate(kr1, i) + an1, want=None)
            assert snapshot(p) == before
        for i in range(AN_N):
            before = snapshot(p)
            call(p, 'keyring-bootstrap', kr1 + mutate(an1, i), want=None)
            assert snapshot(p) == before
        ok('keyring-bootstrap-request-byte-mutations')

        for label, data in (
            ('empty', b''), ('keyring-only', kr1),
            ('short', kr1 + an1[:-1]), ('long', kr1 + an1 + b'x'),
            ('double', (kr1 + an1) * 2),
        ):
            before = snapshot(p)
            call(p, 'keyring-bootstrap', data, want=None)
            assert snapshot(p) == before
            ok('keyring-framing-' + label)

        signed_kr_bad = []
        for label, body in (
            ('magic', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                  magic=b'PZDBKR01')),
            ('magic-r29c', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                       magic=b'PZDBKR02')),
            ('gen-zero', raw_kr_body(p, 0, [(1, SLOT_ACTIVE, pubA)])),
            ('gen-minus', raw_kr_body(p, (1 << 64) - 1,
                                      [(1, SLOT_ACTIVE, pubA)])),
            ('gen-sign', raw_kr_body(p, 1 << 63, [(1, SLOT_ACTIVE, pubA)])),
            ('parent-dev', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                       pdev=p.stat().st_dev + 1)),
            ('parent-ino', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                       pino=p.stat().st_ino + 1)),
            ('anchor-dev', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                       adev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA)],
                                       aino=an_dir(p).stat().st_ino + 1)),
            ('no-slots', raw_kr_body(p, 1, [empty_slot] * KR_SLOTS)),
            ('slot-status-three', raw_kr_body(p, 1, [(1, 3, pubA)])),
            ('slot-status-max', raw_kr_body(p, 1, [(1, (1 << 64) - 1, pubA)])),
            ('slot-empty-id', raw_kr_body(p, 1, [(1, SLOT_EMPTY, zero32)])),
            ('slot-empty-key', raw_kr_body(p, 1, [(0, SLOT_EMPTY, pubA)])),
            ('slot-empty-both', raw_kr_body(p, 1, [(1, SLOT_EMPTY, pubA)])),
            ('slot-active-id-zero', raw_kr_body(p, 1, [(0, SLOT_ACTIVE, pubA)])),
            ('slot-active-key-zero', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, zero32)])),
            ('slot-revoked-id-zero', raw_kr_body(p, 1, [(0, SLOT_REVOKED, pubA)])),
            ('slot-revoked-key-zero', raw_kr_body(p, 1, [(1, SLOT_REVOKED, zero32)])),
            ('duplicate-id', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA),
                                                 (1, SLOT_ACTIVE, pubB)])),
            ('duplicate-id-revoked', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA),
                                                         (1, SLOT_REVOKED, pubB)])),
            ('duplicate-key', raw_kr_body(p, 1, [(1, SLOT_ACTIVE, pubA),
                                                  (2, SLOT_ACTIVE, pubA)])),
            ('duplicate-key-revoked', raw_kr_body(p, 1, [(1, SLOT_REVOKED, pubA),
                                                          (2, SLOT_ACTIVE, pubA)])),
        ):
            assert len(body) == KR_BODY, (label, len(body))
            signed_kr_bad.append((label, sign_root(body)))
        for label, data in signed_kr_bad:
            before = snapshot(p)
            call(p, 'keyring-bootstrap', data + an(p, 1, data), want=None)
            assert snapshot(p) == before
            ok('signed-invalid-keyring-' + label)

        signed_an_bad = []
        for label, body in (
            ('magic', raw_an_body(p, 1, kr1, magic=b'PZDBAN00')),
            ('magic-r29c', raw_an_body(p, 1, kr1, magic=b'PZDBAN01')),
            ('seq-zero', raw_an_body(p, 0, kr1)),
            ('seq-minus', raw_an_body(p, (1 << 64) - 1, kr1)),
            ('seq-sign', raw_an_body(p, 1 << 63, kr1)),
            ('parent-dev', raw_an_body(p, 1, kr1,
                                       pdev=p.stat().st_dev + 1)),
            ('parent-ino', raw_an_body(p, 1, kr1,
                                       pino=p.stat().st_ino + 1)),
            ('anchor-dev', raw_an_body(p, 1, kr1,
                                       adev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', raw_an_body(p, 1, kr1,
                                       aino=an_dir(p).stat().st_ino + 1)),
            ('kgen-zero', raw_an_body(p, 1, kr1, kgen=0)),
            ('kgen-minus', raw_an_body(p, 1, kr1, kgen=(1 << 64) - 1)),
            ('kgen-sign', raw_an_body(p, 1, kr1, kgen=1 << 63)),
            ('kgen-mismatch', raw_an_body(p, 1, kr1, kgen=2)),
            ('khash-flip', raw_an_body(p, 1, kr1,
                                       khash=bytes([1]) + bytes(31))),
        ):
            assert len(body) == AN_BODY, (label, len(body))
            signed_an_bad.append((label, sign_root(body)))
        for label, data in signed_an_bad:
            before = snapshot(p)
            call(p, 'keyring-bootstrap', kr1 + data, want=None)
            assert snapshot(p) == before
            ok('signed-invalid-anchor-' + label)

        call(p, 'keyring-bootstrap', kr1 + an1, want=kr1)
        assert (p / KEYRING).read_bytes() == kr1
        assert (an_dir(p) / ANCHOR).read_bytes() == an1
        assert stat.S_IMODE((p / KEYRING).stat().st_mode) == 0o600
        assert stat.S_IMODE((an_dir(p) / ANCHOR).stat().st_mode) == 0o600
        call(p, 'keyring-status', want=kr1)
        call(p, 'anchor-status', want=an1)
        call(p, 'status', want=b'EMPTY\n')
        ok('root-signed-trusted-keyring-and-anchor-bootstrap')
        before = snapshot(p)
        call(p, 'keyring-bootstrap', kr1 + an1, want=None)
        assert snapshot(p) == before
        ok('bootstrap-rejected-when-keyring-exists')

        # Committed keyring integrity: every byte mutation and metadata fault.
        kq = p / KEYRING
        aq = an_dir(p) / ANCHOR
        for i in range(KR_N):
            kq.write_bytes(mutate(kr1, i))
            kq.chmod(0o600)
            call(p, 'keyring-status', want=None)
            call(p, 'status', want=None)
            call(p, 'anchor-status', want=None)
            assert kq.read_bytes() == mutate(kr1, i)
        kq.write_bytes(kr1)
        kq.chmod(0o600)
        ok('committed-keyring-byte-mutations')
        kq.chmod(0o644)
        call(p, 'keyring-status', want=None)
        call(p, 'status', want=None)
        kq.chmod(0o600)
        ok('keyring-file-mode')
        hl = p / 'kr-hardlink'
        os.link(kq, hl)
        call(p, 'status', want=None)
        hl.unlink()
        ok('keyring-file-hardlink')
        bak = p / 'kr-backup'
        kq.rename(bak)
        kq.symlink_to(bak)
        call(p, 'status', want=None)
        kq.unlink()
        bak.rename(kq)
        ok('keyring-file-symlink')
        for label, data in (('short', kr1[:-1]), ('long', kr1 + b'x'),
                            ('zero', b'')):
            kq.write_bytes(data)
            kq.chmod(0o600)
            call(p, 'status', want=None)
            kq.write_bytes(kr1)
            kq.chmod(0o600)
            ok('keyring-file-size-' + label)
        kq.unlink()
        kq.mkdir(mode=0o600)
        call(p, 'status', want=None)
        kq.rmdir()
        for label, kw in (
            ('parent-dev', {'parent_dev': p.stat().st_dev + 1}),
            ('parent-ino', {'parent_ino': p.stat().st_ino + 1}),
            ('anchor-dev', {'anchor_dev': an_dir(p).stat().st_dev + 1}),
            ('anchor-ino', {'anchor_ino': an_dir(p).stat().st_ino + 1}),
        ):
            wrong = kr(p, 1, [(1, SLOT_ACTIVE, pubA)], **kw)
            kq.write_bytes(wrong)
            kq.chmod(0o600)
            call(p, 'keyring-status', want=None)
            call(p, 'status', want=None)
            kq.write_bytes(kr1)
            kq.chmod(0o600)
            ok('keyring-file-identity-' + label)
        call(p, 'keyring-status', want=kr1)
        ok('keyring-restored')

        # Committed anchor integrity: every byte mutation, metadata faults and
        # signed binding mismatches fail without modifying the domain.
        for i in range(AN_N):
            aq.write_bytes(mutate(an1, i))
            aq.chmod(0o600)
            call(p, 'anchor-status', want=None)
            call(p, 'keyring-status', want=None)
            call(p, 'status', want=None)
            assert aq.read_bytes() == mutate(an1, i)
        aq.write_bytes(an1)
        aq.chmod(0o600)
        ok('committed-anchor-byte-mutations')
        aq.chmod(0o644)
        call(p, 'anchor-status', want=None)
        call(p, 'status', want=None)
        aq.chmod(0o600)
        ok('anchor-file-mode')
        hl = an_dir(p) / 'an-hardlink'
        os.link(aq, hl)
        call(p, 'status', want=None)
        hl.unlink()
        ok('anchor-file-hardlink')
        abak = an_dir(p) / 'an-backup'
        aq.rename(abak)
        aq.symlink_to(abak)
        call(p, 'status', want=None)
        aq.unlink()
        abak.rename(aq)
        ok('anchor-file-symlink')
        for label, data in (('short', an1[:-1]), ('long', an1 + b'x'),
                            ('zero', b'')):
            aq.write_bytes(data)
            aq.chmod(0o600)
            call(p, 'anchor-status', want=None)
            call(p, 'status', want=None)
            aq.write_bytes(an1)
            aq.chmod(0o600)
            ok('anchor-file-size-' + label)
        aq.unlink()
        aq.mkdir(mode=0o600)
        call(p, 'status', want=None)
        aq.rmdir()
        ok('anchor-file-directory')
        bad_an_files = []
        for label, body in (
            ('magic', raw_an_body(p, 1, kr1, magic=b'PZDBAN00')),
            ('magic-r29c', raw_an_body(p, 1, kr1, magic=b'PZDBAN01')),
            ('seq-zero', raw_an_body(p, 0, kr1)),
            ('seq-minus', raw_an_body(p, (1 << 64) - 1, kr1)),
            ('seq-sign', raw_an_body(p, 1 << 63, kr1)),
            ('parent-dev', raw_an_body(p, 1, kr1,
                                       pdev=p.stat().st_dev + 1)),
            ('parent-ino', raw_an_body(p, 1, kr1,
                                       pino=p.stat().st_ino + 1)),
            ('anchor-dev', raw_an_body(p, 1, kr1,
                                       adev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', raw_an_body(p, 1, kr1,
                                       aino=an_dir(p).stat().st_ino + 1)),
            ('kgen-mismatch', raw_an_body(p, 1, kr1, kgen=2)),
            ('khash-flip', raw_an_body(
                p, 1, kr1, khash=bytes([1]) + bytes(31))),
        ):
            bad_an_files.append((label, sign_root(body)))
        bad_an_files.append(('wrong-root',
                             sign(raw_an_body(p, 1, kr1), wrong_root_signer)))
        for label, data in bad_an_files:
            aq.write_bytes(data)
            aq.chmod(0o600)
            call(p, 'anchor-status', want=None)
            call(p, 'keyring-status', want=None)
            call(p, 'status', want=None)
            aq.write_bytes(an1)
            aq.chmod(0o600)
            ok('anchor-file-binding-' + label)
        aq.unlink()
        call(p, 'anchor-status', want=None)
        call(p, 'keyring-status', want=None)
        call(p, 'status', want=None)
        ok('missing-anchor-fails-closed')
        aq.write_bytes(an1)
        aq.chmod(0o600)
        call(p, 'anchor-status', want=an1)
        ok('anchor-restored')

        # State v6 request authentication and signed semantic negatives.
        base_tok = record(p, 1, 1, 0)
        assert len(base_tok) == N and verify_state(base_tok, kr1)
        for i in range(N):
            before = snapshot(p)
            call(p, 'activate', mutate(base_tok, i), want=None)
            assert snapshot(p) == before
        ok('v6-request-composite-and-state-byte-mutations')
        for label, data in (
            ('empty', b''), ('short', base_tok[:-1]), ('long', base_tok + b'x'),
            ('double', base_tok * 2),
        ):
            call(p, 'activate', data, want=None)
            ok('state-framing-' + label)
        wrong_release = sign(body_v4(p, 1, 1, 1, 0),
                             oracle._signer(b'Project Zero R29-C WRONG RELEASE ONLY'))
        call(p, 'activate', wrong_release, want=None)
        ok('wrong-release-signer')
        call(p, 'activate', record(p, 1, 1, 0, key_id=1, key='B'), want=None)
        ok('state-signed-by-key-not-in-keyring')
        forged = bytearray(base_tok[:BODY])
        forged[8] ^= 1
        call(p, 'activate', bytes(forged) + base_tok[BODY:], want=None)
        ok('signature-does-not-authorize-modified-body')
        other_sig = record(p, 2, 2, 1)[BODY:]
        for label, tok in (
            ('zero-signature', base_tok[:BODY] + bytes(64)),
            ('reversed-signature', base_tok[:BODY] + base_tok[BODY:][::-1]),
            ('other-record-signature', base_tok[:BODY] + other_sig),
        ):
            call(p, 'activate', tok, want=None)
            ok('signature-reject-' + label)
        old_key = os.urandom(32)
        call_with_extra_key(p, old_key, 'activate', wrong_release, want=None)
        ok('extra-sealed-fd-no-authority')
        call(p, 'status', want=b'EMPTY\n')
        ok('failed-requests-leave-state-absent')

        # Anchored v6 composite state request framing, root-signed anchor
        # byte integrity, and state-gen/hash binding negatives.
        req_seq = next_anchor_seq(p)
        good_an = sign_root(raw_an_body(p, req_seq, kr1, state=base_tok))
        good = base_tok + good_an
        assert len(good) == N + AN_N
        assert verify_anchor(good_an, kr1, base_tok)
        for label, data in (
            ('state-only', base_tok), ('anchor-only', good_an),
            ('empty', b''), ('short', good[:-1]), ('long', good + b'x'),
            ('double', good * 2),
        ):
            before = snapshot(p)
            call_exact(p, 'activate', data, want=None)
            assert snapshot(p) == before
            ok('state-composite-framing-' + label)
        for i in range(N):
            before = snapshot(p)
            call_exact(p, 'activate', mutate(base_tok, i) + good_an, want=None)
            assert snapshot(p) == before
        ok('state-composite-state-byte-mutations')
        for i in range(AN_N):
            before = snapshot(p)
            call_exact(p, 'activate', base_tok + mutate(good_an, i), want=None)
            assert snapshot(p) == before
        ok('state-composite-anchor-byte-mutations')
        sg = struct.unpack_from('<Q', base_tok, 8)[0]
        bad_state_anchors = [
            ('magic', raw_an_body(p, req_seq, kr1, state=base_tok,
                                  magic=b'PZDBAN00')),
            ('seq-zero', raw_an_body(p, 0, kr1, state=base_tok)),
            ('seq-minus', raw_an_body(p, (1 << 64) - 1, kr1,
                                      state=base_tok)),
            ('seq-sign', raw_an_body(p, 1 << 63, kr1, state=base_tok)),
            ('seq-not-higher', raw_an_body(p, 1, kr1, state=base_tok)),
            ('parent-dev', raw_an_body(p, req_seq, kr1, state=base_tok,
                                       pdev=p.stat().st_dev + 1)),
            ('parent-ino', raw_an_body(p, req_seq, kr1, state=base_tok,
                                       pino=p.stat().st_ino + 1)),
            ('anchor-dev', raw_an_body(p, req_seq, kr1, state=base_tok,
                                       adev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', raw_an_body(p, req_seq, kr1, state=base_tok,
                                       aino=an_dir(p).stat().st_ino + 1)),
            ('kgen-zero', raw_an_body(p, req_seq, kr1, state=base_tok,
                                      kgen=0)),
            ('khash-flip', raw_an_body(
                p, req_seq, kr1, state=base_tok,
                khash=bytes([1]) + bytes(31))),
            ('state-absent', raw_an_body(p, req_seq, kr1, state=None)),
            ('state-gen-zero', raw_an_body(p, req_seq, kr1,
                                           state=base_tok, sgen=0)),
            ('state-gen-wrong', raw_an_body(p, req_seq, kr1,
                                            state=base_tok, sgen=sg + 1)),
            ('state-gen-sign', raw_an_body(p, req_seq, kr1, state=base_tok,
                                           sgen=1 << 63)),
            ('state-hash-zero', raw_an_body(p, req_seq, kr1,
                                            state=base_tok,
                                            shash=bytes(32))),
            ('state-hash-flip', raw_an_body(
                p, req_seq, kr1, state=base_tok,
                shash=bytes([1]) + bytes(31))),
            ('keyring-gen-two', raw_an_body(
                p, req_seq, kr(p, 2, [(1, SLOT_ACTIVE, pubA)]),
                state=base_tok)),
        ]
        for label, body in bad_state_anchors:
            before = snapshot(p)
            call_exact(p, 'activate', base_tok + sign_root(body), want=None)
            assert snapshot(p) == before
            ok('state-composite-anchor-invalid-' + label)
        for label, signer in (('wrong-root', wrong_root_signer),
                              ('release-signer', release_signer('A'))):
            body = raw_an_body(p, req_seq, kr1, state=base_tok)
            before = snapshot(p)
            call_exact(p, 'activate', base_tok + sign(body, signer), want=None)
            assert snapshot(p) == before
            ok('state-composite-anchor-signer-' + label)
        assert verify_anchor((an_dir(p) / ANCHOR).read_bytes(), kr1)

        # Correctly signed but semantically malformed v6 records.
        s1 = profile_slot(p, 1)
        s2 = profile_slot(p, 2)
        d1, i1 = struct.unpack('<QQ', s1[8:24])
        d2, i2 = struct.unpack('<QQ', s2[8:24])
        h1, h2 = s1[24:], s2[24:]
        inact = bytes(56)

        def rawslot(ident, dev, ino, digest):
            return struct.pack('<QQQ', ident, dev, ino) + digest

        def rawbody(gen, key_id, cur, prev, magic=MAGIC, pdev=None, pino=None):
            st = p.stat()
            body = (magic + struct.pack('<QQ', gen, key_id) + cur[:8] +
                    struct.pack('<QQ',
                                st.st_dev if pdev is None else pdev,
                                st.st_ino if pino is None else pino) +
                    cur[8:] + prev)
            assert len(body) == BODY, len(body)
            return body

        bad_records = []
        for label, body in (
            ('magic-v5', rawbody(1, 1, rawslot(1, d1, i1, h1), inact,
                                 magic=b'PZDBAC05')),
            ('magic-v4', rawbody(1, 1, rawslot(1, d1, i1, h1), inact, magic=MAGIC4)),
            ('magic-v3', rawbody(1, 1, rawslot(1, d1, i1, h1), inact, magic=MAGIC3)),
            ('magic-v2', rawbody(1, 1, rawslot(1, d1, i1, h1), inact, magic=MAGIC2)),
            ('magic-v1', rawbody(1, 1, rawslot(1, d1, i1, h1), inact, magic=MAGIC1)),
            ('gen-zero', rawbody(0, 1, rawslot(1, d1, i1, h1), inact)),
            ('gen-minus', rawbody((1 << 64) - 1, 1,
                                  rawslot(1, d1, i1, h1), inact)),
            ('gen-sign', rawbody(1 << 63, 1, rawslot(1, d1, i1, h1), inact)),
            ('key-id-zero', rawbody(1, 0, rawslot(1, d1, i1, h1), inact)),
            ('key-id-unknown', rawbody(1, 99, rawslot(1, d1, i1, h1), inact)),
            ('parent-dev', rawbody(1, 1, rawslot(1, d1, i1, h1), inact,
                                   pdev=p.stat().st_dev + 1)),
            ('parent-ino', rawbody(1, 1, rawslot(1, d1, i1, h1), inact,
                                   pino=p.stat().st_ino + 1)),
            ('current-zero-id', rawbody(1, 1, rawslot(0, d1, i1, h1), inact)),
            ('current-id-three', rawbody(1, 1, rawslot(3, d1, i1, h1), inact)),
            ('current-id1-pin2', rawbody(1, 1, rawslot(1, d2, i2, h2), inact)),
            ('current-id2-pin1', rawbody(1, 1, rawslot(2, d1, i1, h1), inact)),
            ('current-bad-dev', rawbody(1, 1, rawslot(1, d1 + 1, i1, h1), inact)),
            ('current-bad-ino', rawbody(1, 1, rawslot(1, d1, i1 + 1, h1), inact)),
            ('current-zero-hash', rawbody(1, 1, rawslot(1, d1, i1, zero32), inact)),
            ('current-pin2-hash', rawbody(1, 1, rawslot(1, d1, i1, h2), inact)),
            ('inactive-dev', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                     rawslot(0, 1, 0, zero32))),
            ('inactive-ino', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                     rawslot(0, 0, 1, zero32))),
            ('inactive-hash', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                      rawslot(0, 0, 0, h1))),
            ('inactive-id', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                    rawslot(3, 0, 0, zero32))),
            ('previous-rc1-on-activate', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                                  rawslot(1, d1, i1, h1))),
            ('previous-pin2', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                      rawslot(1, d2, i2, h2))),
            ('previous-id2', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                     rawslot(2, d2, i2, h2))),
            ('previous-dev', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                     rawslot(1, d1 + 1, i1, h1))),
            ('previous-ino', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                     rawslot(1, d1, i1 + 1, h1))),
            ('previous-hash', rawbody(1, 1, rawslot(1, d1, i1, h1),
                                      rawslot(1, d1, i1, h2))),
        ):
            bad_records.append((label, sign(body, release_signer('A'))))
        for label, tok in bad_records:
            before = snapshot(p)
            call(p, 'activate', tok, want=None)
            assert snapshot(p) == before
            ok('signed-invalid-state-' + label)

        # Unsafe state pending residue is never removed; authenticated valid
        # residue is cleaned after the request authenticates.
        for label, maker in (
            ('symlink', lambda q: q.symlink_to('/dev/null')),
            ('directory', lambda q: q.mkdir(mode=0o700)),
            ('mode', lambda q: (q.write_bytes(b'x'), q.chmod(0o644))),
            ('oversize', lambda q: (q.write_bytes(bytes(N + 1)), q.chmod(0o600))),
            ('hardlink', lambda q: (q.write_bytes(b'x'), q.chmod(0o600),
                                    os.link(q, q.parent / 'plink'))),
        ):
            q = p / PENDING
            remove_path(q)
            maker(q)
            before = snapshot(p)
            call(p, 'activate', base_tok, want=None)
            assert snapshot(p) == before
            ok('unsafe-state-pending-' + label)
            if label == 'hardlink':
                remove_path(p / 'plink')
            remove_path(q)
        write_pending(p, b'valid-residue')
        before = snapshot(p)
        call(p, 'activate', wrong_release, want=None)
        assert snapshot(p) == before
        ok('state-auth-before-pending-cleanup')
        call_with_extra_key(p, old_key, 'activate', base_tok, want=base_tok)
        assert (p / STATE).read_bytes() == base_tok and not (p / PENDING).exists()
        assert stat.S_IMODE((p / STATE).stat().st_mode) == 0o600
        ok('valid-state-pending-cleaned')

        g = 1
        state_tok = base_tok

        def bstate():
            assert (p / STATE).read_bytes() == state_tok
            st = (p / STATE).stat()
            assert stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1

        bstate()
        call(p, 'status', want=state_tok)
        ok('signed-v6-state-status')
        core_checks(p, 1, prefix='activated-rc1-core')
        call(p, 'core-version', pre=lambda: deny(319), want=None)
        ok('core-memfd-denied')
        call(p, 'core-version', pre=lambda: deny(322), want=None)
        ok('core-execveat-denied')
        call(p, 'core-version', pre=lambda: deny(316, 263, 74), want=VERSION)
        ok('core-readonly-syscalls')
        landlock_checks(p, 1, base / 'llwork-rc1', 'rc1')
        active_tree_faults(p, 1, 'rc1')

        # State metadata refusals and every byte mutation of committed state.
        q = p / STATE
        q.chmod(0o644)
        call(p, 'status', want=None)
        q.chmod(0o600)
        ok('state-mode')
        hl = p / 'state-hardlink'
        os.link(q, hl)
        call(p, 'status', want=None)
        hl.unlink()
        ok('state-hardlink')
        bak = p / 'state-backup'
        q.rename(bak)
        q.symlink_to(bak)
        call(p, 'status', want=None)
        q.unlink()
        bak.rename(q)
        ok('state-symlink')
        for label, data in (('short', state_tok[:-1]),
                            ('long', state_tok + b'x'), ('zero', b'')):
            q.write_bytes(data)
            q.chmod(0o600)
            call(p, 'status', want=None)
            q.write_bytes(state_tok)
            q.chmod(0o600)
            ok('state-size-' + label)
        q.unlink()
        q.mkdir(mode=0o600)
        call(p, 'status', want=None)
        q.rmdir()
        q.write_bytes(state_tok)
        q.chmod(0o600)
        ok('state-directory')
        q.write_bytes(record(p, g, 1, 0, key_id=1, key='B'))
        q.chmod(0o600)
        call(p, 'status', want=None)
        q.write_bytes(record(p, g, 1, 0, key_id=99, key='A'))
        q.chmod(0o600)
        call(p, 'status', want=None)
        q.write_bytes(state_tok)
        q.chmod(0o600)
        ok('state-wrong-and-unknown-authority')
        for i in range(N):
            bad = mutate(state_tok, i)
            q.write_bytes(bad)
            q.chmod(0o600)
            call(p, 'status', want=None)
            call(p, 'core-version', want=None)
            assert q.read_bytes() == bad
        q.write_bytes(state_tok)
        q.chmod(0o600)
        ok('state-byte-mutations')
        q.write_bytes(mutate(state_tok, 20))
        q.chmod(0o600)
        before = snapshot(p)
        call(p, 'rollback', record(p, g + 1, 0, 0), want=None)
        assert snapshot(p) == before
        q.write_bytes(state_tok)
        q.chmod(0o600)
        ok('state-mutation-blocks-rollback')
        bstate()

        # Direction, stale generation and signed malformed upgrade requests.
        call(p, 'activate', record(p, g + 1, 2, 0), want=None)
        ok('activate-while-active-refused')
        before = snapshot(p)
        for label, tok in (
            ('stale-same-gen', record(p, g, 2, 1)),
            ('future-gen', record(p, g + 2, 2, 1)),
            ('zero-gen', record(p, 0, 2, 1)),
        ):
            call(p, 'upgrade', tok, want=None)
            assert snapshot(p) == before
            ok('upgrade-reject-' + label)
        upgrade = record(p, g + 1, 2, 1)
        ub = upgrade[:BODY]
        upbad = [
            ('activate-form', rawbody(g + 1, 1, rawslot(2, d2, i2, h2), inact)),
            ('current-one', rawbody(g + 1, 1, rawslot(1, d1, i1, h1),
                                    rawslot(1, d1, i1, h1))),
            ('previous-zero', rawbody(g + 1, 1, rawslot(2, d2, i2, h2), inact)),
            ('previous-dev', rawbody(g + 1, 1, rawslot(2, d2, i2, h2),
                                     rawslot(1, d1 + 1, i1, h1))),
            ('previous-ino', rawbody(g + 1, 1, rawslot(2, d2, i2, h2),
                                     rawslot(1, d1, i1 + 1, h1))),
            ('previous-hash', rawbody(g + 1, 1, rawslot(2, d2, i2, h2),
                                      rawslot(1, d1, i1, h2))),
            ('current-pin1', rawbody(g + 1, 1, rawslot(2, d1, i1, h1),
                                     rawslot(1, d1, i1, h1))),
            ('parent-dev', rawbody(g + 1, 1, rawslot(2, d2, i2, h2),
                                   rawslot(1, d1, i1, h1),
                                   pdev=p.stat().st_dev + 1)),
        ]
        for label, body in upbad:
            before = snapshot(p)
            call(p, 'upgrade', sign(body, release_signer('A')), want=None)
            assert snapshot(p) == before
            ok('upgrade-signed-invalid-' + label)
        call(p, 'rollback', upgrade, want=None)
        ok('rollback-rejects-upgrade-token')
        f = p / A.DEST / 'r25g/pz-core'
        original = f.read_bytes()
        f.write_bytes(mutate(original, 0))
        before = snapshot(p)
        call(p, 'upgrade', upgrade, want=None)
        assert snapshot(p) == before
        f.write_bytes(original)
        ok('upgrade-rejects-corrupt-current')
        f2 = p / C.DEST / 'r25g/pz-core'
        original2 = f2.read_bytes()
        f2.write_bytes(mutate(original2, 0))
        before = snapshot(p)
        call(p, 'upgrade', upgrade, want=None)
        assert snapshot(p) == before
        f2.write_bytes(original2)
        ok('upgrade-rejects-corrupt-successor')

        # Successful upgrade, RC2 inspection, old managers fail closed.
        call(p, 'upgrade', upgrade, want=upgrade)
        g += 1
        state_tok = upgrade
        bstate()
        ok('actual-rc1-to-rc2-signed-upgrade')
        call(p, 'status', want=upgrade)
        core_checks(p, 2, prefix='upgraded-rc2-core')
        landlock_checks(p, 2, base / 'llwork-rc2', 'rc2')
        active_tree_faults(p, 2, 'rc2')
        before = snapshot(p)
        old_key = os.urandom(32)
        for cmd, data in (('status', b''), ('core-version', b''),
                          ('anchor-status', b''),
                          ('activate', record(p, g + 1, 1, 0)),
                          ('rollback', record(p, g + 1, 0, 0))):
            call(p, cmd, data, want=None, exe=OLD_A)
            old_call(p, cmd, old_key, data, want=None, exe=OLD_E)
            old_call(p, cmd, old_key, data, want=None, exe=OLD_C)
            call(p, cmd, data, want=None, exe=OLD_B)
            call(p, cmd, data, want=None, exe=OLD_R29C)
        call(p, 'keyring-status', want=None, exe=OLD_A)
        call(p, 'keyring-status', want=None, exe=OLD_B)
        call(p, 'keyring-status', want=None, exe=OLD_R29C)
        call(p, 'keyring-bootstrap', kr1 + an1, want=None, exe=OLD_A)
        call(p, 'keyring-bootstrap', kr1 + an1, want=None, exe=OLD_B)
        call(p, 'keyring-bootstrap', kr1 + an1, want=None, exe=OLD_R29C)
        assert snapshot(p) == before
        ok('old-managers-fail-closed-on-v6-state-and-commands')
        call(p, 'upgrade', upgrade, want=None)
        ok('stale-upgrade-token-refused')

        # Malformed rollback requests, then corrupt-current rollback.
        rollback = record(p, g + 1, 1, 0)
        rbad = [
            ('previous-nonzero', rawbody(g + 1, 1, rawslot(1, d1, i1, h1),
                                         rawslot(1, d1, i1, h1))),
            ('current-two', rawbody(g + 1, 1, rawslot(2, d2, i2, h2),
                                    rawslot(1, d1, i1, h1))),
            ('deactivate-prev-nonzero', rawbody(g + 1, 1, rawslot(0, 0, 0, zero32),
                                                rawslot(1, d1, i1, h1))),
            ('deactivate-nonzero-hash', rawbody(g + 1, 1, rawslot(0, 0, 0, zero32),
                                                rawslot(0, 0, 0, h1))),
            ('wrong-dev', rawbody(g + 1, 1, rawslot(1, d1 + 1, i1, h1), inact)),
            ('wrong-ino', rawbody(g + 1, 1, rawslot(1, d1, i1 + 1, h1), inact)),
            ('wrong-hash', rawbody(g + 1, 1, rawslot(1, d1, i1, h2), inact)),
            ('same-gen', record(p, g, 1, 0)[:BODY]),
            ('key-id-unknown', rawbody(g + 1, 99, rawslot(1, d1, i1, h1), inact)),
        ]
        for label, body in rbad:
            before = snapshot(p)
            call(p, 'rollback', sign(body, release_signer('A')), want=None)
            assert snapshot(p) == before
            ok('rollback-signed-invalid-' + label)
        f2 = p / C.DEST / 'r25g/pz-core'
        original2 = f2.read_bytes()
        f2.write_bytes(mutate(original2, 0))
        call(p, 'status', want=None)
        call(p, 'core-version', want=None)
        ok('corrupt-current-blocks-status-and-launch')
        call(p, 'rollback', rollback, want=rollback)
        g += 1
        state_tok = rollback
        bstate()
        ok('rollback-corrupt-current-succeeds')
        assert (p / C.DEST / 'r25g/pz-core').read_bytes() == mutate(original2, 0)
        f2.write_bytes(original2)
        call(p, 'status', want=rollback)
        core_checks(p, 1, prefix='post-rollback-core')

        # Retained previous corruption blocks rollback; current stays active.
        upgrade2 = record(p, g + 1, 2, 1)
        call(p, 'upgrade', upgrade2, want=upgrade2)
        g += 1
        state_tok = upgrade2
        bstate()
        f = p / A.DEST / 'r25g/pz-core'
        original = f.read_bytes()
        f.write_bytes(mutate(original, 0))
        retry_rb = record(p, g + 1, 1, 0)
        before = snapshot(p)
        call(p, 'rollback', retry_rb, want=None)
        assert snapshot(p) == before
        call(p, 'status', want=upgrade2)
        f.write_bytes(original)
        ok('rollback-rejects-corrupt-previous')
        d = p / A.DEST / 'r25g/fixtures'
        d.chmod(0o700)
        before = snapshot(p)
        call(p, 'rollback', retry_rb, want=None)
        assert snapshot(p) == before
        d.chmod(0o755)
        ok('rollback-rejects-previous-dir-mode')
        call(p, 'rollback', retry_rb, want=retry_rb)
        g += 1
        state_tok = retry_rb
        bstate()
        ok('restored-previous-rollback')
        core_checks(p, 1, prefix='after-previous-rollback')

        # Deactivation succeeds even with corrupt current target.
        f = p / A.DEST / 'r25g/pz-core'
        original = f.read_bytes()
        f.write_bytes(mutate(original, 0))
        deact = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact, want=deact)
        g += 1
        state_tok = deact
        bstate()
        f.write_bytes(original)
        call(p, 'status', want=deact)
        call(p, 'core-version', want=None)
        ok('deactivate-corrupt-current')

        # Direct RC2 fresh activation; rollback with missing current dir.
        direct = record(p, g + 1, 2, 0)
        call(p, 'activate', direct, want=direct)
        g += 1
        state_tok = direct
        bstate()
        core_checks(p, 2, prefix='direct-rc2-core')
        moved = base / 'moved-rc2'
        shutil.move(str(p / C.DEST), str(moved))
        call(p, 'status', want=None)
        call(p, 'core-version', want=None)
        deact2 = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact2, want=deact2)
        g += 1
        state_tok = deact2
        bstate()
        shutil.move(str(moved), str(p / C.DEST))
        call(p, 'status', want=deact2)
        ok('rollback-missing-current-deactivates')
        verify_trees(p, 'general-after-chains')

        # Exhaustive restored-previous tree mutation matrix for rollback.
        act = record(p, g + 1, 1, 0)
        call(p, 'activate', act, want=act)
        g += 1
        state_tok = act
        up = record(p, g + 1, 2, 1)
        call(p, 'upgrade', up, want=up)
        g += 1
        state_tok = up
        rb = record(p, g + 1, 1, 0)
        f1, d1d, _ = V1.check_archive(A.bundle()[0], A.CHASH)
        for rel, (data, mode) in sorted(f1.items()):
            path = p / A.DEST / rel
            write = bytearray(data)
            write[0] ^= 1
            path.write_bytes(write)
            path.chmod(mode)
            before = snapshot(p)
            call(p, 'rollback', rb, want=None)
            assert snapshot(p) == before
            path.write_bytes(data)
            path.chmod(mode)
        ok('rollback-target-file-mutations')
        expected_dirs1 = {
            pathlib.PurePosixPath(x).relative_to(V1.NAME).as_posix(): mode
            for x, mode in d1d.items()
        }
        for rel, mode in sorted(expected_dirs1.items()):
            path = p / A.DEST if rel == '.' else p / A.DEST / rel
            alt = 0o700 if mode == 0o755 else 0o755
            path.chmod(alt)
            before = snapshot(p)
            call(p, 'rollback', rb, want=None)
            assert snapshot(p) == before
            path.chmod(mode)
        ok('rollback-target-directory-mode-mutations')
        extra = p / A.DEST / 'extra-rollback-file'
        extra.write_bytes(b'x')
        extra.chmod(0o644)
        before = snapshot(p)
        call(p, 'rollback', rb, want=None)
        assert snapshot(p) == before
        extra.unlink()
        victim = p / A.DEST / 'r25g/fixtures/forward.pzir'
        saved = victim.read_bytes()
        victim.unlink()
        before = snapshot(p)
        call(p, 'rollback', rb, want=None)
        assert snapshot(p) == before
        victim.write_bytes(saved)
        victim.chmod(0o644)
        victim.unlink()
        victim.symlink_to('/dev/null')
        before = snapshot(p)
        call(p, 'rollback', rb, want=None)
        assert snapshot(p) == before
        victim.unlink()
        victim.write_bytes(saved)
        victim.chmod(0o644)
        ok('rollback-target-special-entries')
        call(p, 'rollback', rb, want=rb)
        g += 1
        state_tok = rb
        bstate()
        deact3 = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact3, want=deact3)
        g += 1
        state_tok = deact3
        f = p / A.DEST / 'r25g/pz-core'
        original = f.read_bytes()
        original_mode = stat.S_IMODE(f.stat().st_mode)
        f.write_bytes(mutate(original, 0))
        before = snapshot(p)
        call(p, 'activate', record(p, g + 1, 1, 0), want=None)
        assert snapshot(p) == before
        f.write_bytes(original)
        f.chmod(original_mode)
        ok('activate-rejects-corrupt-target')
        verify_trees(p, 'general-final')

        # Keyring+anchor update monotonicity, composite byte mutations and
        # pending residue for both directories.
        kr2 = kr(p, 2, [(1, SLOT_ACTIVE, pubA), (2, SLOT_ACTIVE, pubB)])
        an2 = an(p, None, kr2)
        req2 = kr2 + an2
        assert verify_keyring(kr2) and verify_anchor(an2, kr2, state_tok)
        bad_updates = [
            ('same-generation', kr(p, 1, [(1, SLOT_ACTIVE, pubA),
                                          (2, SLOT_ACTIVE, pubB)])),
            ('zero-generation', kr(p, 0, [(1, SLOT_ACTIVE, pubA),
                                          (2, SLOT_ACTIVE, pubB)])),
            ('drop-old-key', kr(p, 2, [(2, SLOT_ACTIVE, pubB)])),
            ('replace-old-key', kr(p, 2, [(1, SLOT_ACTIVE, pubB)])),
            ('add-revoked-key', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                          (2, SLOT_REVOKED, pubB)])),
            ('duplicate-id', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                       (1, SLOT_ACTIVE, pubB)])),
            ('duplicate-key', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                        (2, SLOT_ACTIVE, pubA)])),
            ('no-keys', kr(p, 2, [])),
            ('parent-dev', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                      (2, SLOT_ACTIVE, pubB)],
                              parent_dev=p.stat().st_dev + 1)),
            ('parent-ino', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                      (2, SLOT_ACTIVE, pubB)],
                              parent_ino=p.stat().st_ino + 1)),
            ('anchor-dev', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                      (2, SLOT_ACTIVE, pubB)],
                              anchor_dev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', kr(p, 2, [(1, SLOT_ACTIVE, pubA),
                                      (2, SLOT_ACTIVE, pubB)],
                              anchor_ino=an_dir(p).stat().st_ino + 1)),
        ]
        for label, tok in bad_updates:
            before = snapshot(p)
            call(p, 'keyring-update', tok + an(p, None, tok), want=None)
            assert snapshot(p) == before
            ok('keyring-update-signed-invalid-' + label)
        upd_seq = next_anchor_seq(p)
        upd_sgen = struct.unpack_from('<Q', state_tok, 8)[0]
        bad_update_anchors = [
            ('seq-zero', raw_an_body(p, 0, kr2)),
            ('seq-minus', raw_an_body(p, (1 << 64) - 1, kr2)),
            ('seq-sign', raw_an_body(p, 1 << 63, kr2)),
            ('seq-not-higher', raw_an_body(p, 1, kr2)),
            ('parent-dev', raw_an_body(p, 2, kr2,
                                       pdev=p.stat().st_dev + 1)),
            ('parent-ino', raw_an_body(p, 2, kr2,
                                       pino=p.stat().st_ino + 1)),
            ('anchor-dev', raw_an_body(p, 2, kr2,
                                       adev=an_dir(p).stat().st_dev + 1)),
            ('anchor-ino', raw_an_body(p, 2, kr2,
                                       aino=an_dir(p).stat().st_ino + 1)),
            ('kgen-old', raw_an_body(p, 2, kr2, kgen=1)),
            ('khash-flip', raw_an_body(
                p, 2, kr2, khash=bytes([1]) + bytes(31))),
            ('state-absent-binding', raw_an_body(
                p, upd_seq, kr2, state=None)),
            ('state-gen-wrong', raw_an_body(
                p, upd_seq, kr2, state=state_tok, sgen=upd_sgen + 1)),
            ('state-gen-zero-canonical', raw_an_body(
                p, upd_seq, kr2, state=state_tok, sgen=0, shash=bytes(32))),
            ('state-hash-flip', raw_an_body(
                p, upd_seq, kr2, state=state_tok,
                shash=bytes([1]) + bytes(31))),
        ]
        for label, body in bad_update_anchors:
            before = snapshot(p)
            call(p, 'keyring-update', kr2 + sign_root(body), want=None)
            assert snapshot(p) == before
            ok('keyring-update-signed-invalid-anchor-' + label)
        wrong_kr_sig = sign(keyring_body(
            p, an_dir(p), 2, [(1, SLOT_ACTIVE, pubA),
                              (2, SLOT_ACTIVE, pubB)]), wrong_root_signer)
        wrong_an_body = raw_an_body(p, 2, kr2)
        before = snapshot(p)
        call(p, 'keyring-update',
             wrong_kr_sig + an(p, None, wrong_kr_sig), want=None)
        call(p, 'keyring-update',
             kr2 + sign(wrong_an_body, wrong_root_signer), want=None)
        call(p, 'keyring-update',
             kr2 + sign(wrong_an_body, release_signer('A')), want=None)
        assert snapshot(p) == before
        ok('keyring-update-wrong-root-and-release-signer')
        for i in range(KR_N):
            before = snapshot(p)
            call(p, 'keyring-update', mutate(kr2, i) + an2, want=None)
            assert snapshot(p) == before
        for i in range(AN_N):
            before = snapshot(p)
            call(p, 'keyring-update', kr2 + mutate(an2, i), want=None)
            assert snapshot(p) == before
        ok('keyring-update-request-byte-mutations')
        for label, data in (
            ('empty', b''), ('keyring-only', kr2),
            ('short', req2[:-1]), ('long', req2 + b'x'), ('double', req2 * 2),
        ):
            before = snapshot(p)
            call(p, 'keyring-update', data, want=None)
            assert snapshot(p) == before
            ok('keyring-update-framing-' + label)
        for label, maker in (
            ('symlink', lambda q: q.symlink_to('/dev/null')),
            ('directory', lambda q: q.mkdir(mode=0o700)),
            ('mode', lambda q: (q.write_bytes(b'x'), q.chmod(0o644))),
            ('oversize', lambda q: (q.write_bytes(bytes(KR_N + 1)),
                                     q.chmod(0o600))),
            ('hardlink', lambda q: (q.write_bytes(b'x'), q.chmod(0o600),
                                    os.link(q, q.parent / 'kplink'))),
        ):
            qk = p / KPENDING
            remove_path(qk)
            maker(qk)
            before = snapshot(p)
            call(p, 'keyring-update', req2, want=None)
            assert snapshot(p) == before
            ok('unsafe-keyring-pending-' + label)
            if label == 'hardlink':
                remove_path(p / 'kplink')
            remove_path(qk)
        for label, maker in (
            ('symlink', lambda q: q.symlink_to('/dev/null')),
            ('directory', lambda q: q.mkdir(mode=0o700)),
            ('mode', lambda q: (q.write_bytes(b'x'), q.chmod(0o644))),
            ('oversize', lambda q: (q.write_bytes(bytes(AN_N + 1)),
                                     q.chmod(0o600))),
            ('hardlink', lambda q: (q.write_bytes(b'x'), q.chmod(0o600),
                                    os.link(q, q.parent / 'aplink'))),
        ):
            qa = an_dir(p) / APENDING
            remove_path(qa)
            maker(qa)
            before = snapshot(p)
            call(p, 'keyring-update', req2, want=None)
            assert snapshot(p) == before
            ok('unsafe-anchor-pending-' + label)
            if label == 'hardlink':
                remove_path(an_dir(p) / 'aplink')
            remove_path(qa)
        write_kpending(p, b'valid-kr-residue')
        write_apending(p, b'valid-an-residue')
        before = snapshot(p)
        call(p, 'keyring-update', wrong_kr_sig + an(p, None, wrong_kr_sig),
             want=None)
        assert snapshot(p) == before
        ok('keyring-auth-before-pending-cleanup')
        call(p, 'keyring-update', req2, want=kr2)
        assert (p / KEYRING).read_bytes() == kr2
        assert (an_dir(p) / ANCHOR).read_bytes() == an2
        assert not (p / KPENDING).exists()
        assert not (an_dir(p) / APENDING).exists()
        assert stat.S_IMODE((p / KEYRING).stat().st_mode) == 0o600
        assert stat.S_IMODE((an_dir(p) / ANCHOR).stat().st_mode) == 0o600
        ok('valid-pending-cleaned-and-rotation-installed')
        call(p, 'keyring-status', want=kr2)
        call(p, 'anchor-status', want=an2)
        call(p, 'status', want=state_tok)
        ok('old-state-remains-valid-under-additive-rotation')

        # Transition signed by newly active rotated key B.
        actB = record(p, g + 1, 2, 0, key_id=2, key='B')
        call(p, 'activate', actB, want=actB)
        g += 1
        state_tok = actB
        bstate()
        core_checks(p, 2, prefix='rotated-key-b-core')
        ok('transition-signed-by-rotated-key-b')

        # Revocation of A: B-state remains valid, A requests fail closed.
        kr3 = kr(p, 3, [(1, SLOT_REVOKED, pubA),
                        (2, SLOT_ACTIVE, pubB)])
        an3 = an(p, None, kr3)
        write_apending(p, b'valid-anchor-stale-residue')
        call(p, 'keyring-update', kr3 + an3, want=kr3)
        assert not (an_dir(p) / APENDING).exists()
        assert (an_dir(p) / ANCHOR).read_bytes() == an3
        call(p, 'keyring-status', want=kr3)
        call(p, 'anchor-status', want=an3)
        call(p, 'status', want=state_tok)
        call(p, 'core-version', want=VERSION)
        ok('revocation-of-a-preserves-b-state-and-anchor')
        before = snapshot(p)
        call(p, 'rollback', record(p, g + 1, 0, 0, key_id=1, key='A'), want=None)
        call(p, 'upgrade', record(p, g + 1, 2, 1, key_id=1, key='A'), want=None)
        assert snapshot(p) == before
        ok('requests-signed-by-revoked-a-rejected')
        for label, tok in (
            ('unrevoke-a', kr(p, 4, [(1, SLOT_ACTIVE, pubA),
                                     (2, SLOT_ACTIVE, pubB)])),
            ('drop-a', kr(p, 4, [(2, SLOT_ACTIVE, pubB)])),
            ('change-revoked-a-key', kr(p, 4, [(1, SLOT_REVOKED, pubC),
                                               (2, SLOT_ACTIVE, pubB)])),
            ('revoke-new-key-directly', kr(p, 4, [(1, SLOT_REVOKED, pubA),
                                                   (2, SLOT_ACTIVE, pubB),
                                                   (3, SLOT_REVOKED, pubC)])),
        ):
            before = snapshot(p)
            call(p, 'keyring-update', tok + an(p, None, tok), want=None)
            assert snapshot(p) == before
            ok('keyring-update-locked-revocation-' + label)

        # Add rotated active C; transition signed by C replaces state.
        kr4 = kr(p, 4, [(1, SLOT_REVOKED, pubA),
                        (2, SLOT_ACTIVE, pubB),
                        (3, SLOT_ACTIVE, pubC)])
        an4 = an(p, None, kr4)
        call(p, 'keyring-update', kr4 + an4, want=kr4)
        call(p, 'keyring-status', want=kr4)
        call(p, 'anchor-status', want=an4)
        call(p, 'status', want=state_tok)
        ok('rotation-adds-active-key-c')
        actC = record(p, g + 1, 0, 0, key_id=3, key='C')
        call(p, 'rollback', actC, want=actC)
        g += 1
        state_tok = actC
        bstate()
        call(p, 'status', want=state_tok)
        call(p, 'core-version', want=None)
        ok('deactivation-signed-by-rotated-key-c')
        actC2 = record(p, g + 1, 2, 0, key_id=3, key='C')
        call(p, 'activate', actC2, want=actC2)
        g += 1
        state_tok = actC2
        bstate()
        core_checks(p, 2, prefix='rotated-key-c-core')
        ok('activation-signed-by-rotated-key-c')

        # Revoke B while C-state remains valid.
        kr5 = kr(p, 5, [(1, SLOT_REVOKED, pubA),
                        (2, SLOT_REVOKED, pubB),
                        (3, SLOT_ACTIVE, pubC)])
        an5 = an(p, None, kr5)
        call(p, 'keyring-update', kr5 + an5, want=kr5)
        call(p, 'keyring-status', want=kr5)
        call(p, 'anchor-status', want=an5)
        call(p, 'status', want=state_tok)
        call(p, 'core-version', want=VERSION)
        before = snapshot(p)
        call(p, 'rollback', record(p, g + 1, 0, 0, key_id=2, key='B'), want=None)
        assert snapshot(p) == before
        ok('revocation-of-b-preserves-c-state-and-rejects-b')

        # All keys revoked: keyring/anchor commands still report authority,
        # all state authority fails closed without mutation.
        kr6 = kr(p, 6, [(1, SLOT_REVOKED, pubA),
                        (2, SLOT_REVOKED, pubB),
                        (3, SLOT_REVOKED, pubC)])
        an6 = an(p, None, kr6)
        call(p, 'keyring-update', kr6 + an6, want=kr6)
        call(p, 'keyring-status', want=kr6)
        call(p, 'anchor-status', want=an6)
        before = snapshot(p)
        for cmd, data in (
            ('status', b''),
            ('core-version', b''),
            ('core-catalog', b''),
            ('rollback', record(p, g + 1, 0, 0, key_id=3, key='C')),
            ('upgrade', record(p, g + 1, 2, 1, key_id=3, key='C')),
            ('activate', record(p, g + 1, 2, 0, key_id=3, key='C')),
        ):
            call(p, cmd, data, want=None)
        assert snapshot(p) == before
        ok('all-revoked-keyring-fails-state-authority-closed')
        before = snapshot(p)
        kr7 = kr(p, 7, [(1, SLOT_REVOKED, pubA),
                        (2, SLOT_REVOKED, pubB),
                        (3, SLOT_ACTIVE, pubC)])
        call(p, 'keyring-update', kr7 + an(p, None, kr7), want=None)
        assert snapshot(p) == before
        ok('all-revoked-keyring-cannot-revive-c')
        verify_trees(p, 'post-rotation-all-revoked')

        # State signed by a subsequently revoked key fails closed even if a
        # different active key exists; revocation is sticky and not recoverable.
        pr, _ = mkpair(base, 'revoked-state')
        publish(pr, A)
        krr1 = kr(pr, 1, [(1, SLOT_ACTIVE, pubA)])
        anr1 = an(pr, 1, krr1)
        call(pr, 'keyring-bootstrap', krr1 + anr1, want=krr1)
        tokr = record(pr, 1, 1, 0, key_id=1, key='A')
        call(pr, 'activate', tokr, want=tokr)
        krr2 = kr(pr, 2, [(1, SLOT_REVOKED, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        anr2 = an(pr, None, krr2)
        call(pr, 'keyring-update', krr2 + anr2, want=krr2)
        before = snapshot(pr)
        for cmd, data in (
            ('status', b''), ('core-version', b''), ('core-catalog', b''),
            ('rollback', record(pr, 2, 0, 0, key_id=2, key='B')),
            ('activate', record(pr, 2, 1, 0, key_id=2, key='B')),
        ):
            call(pr, cmd, data, want=None)
            assert snapshot(pr) == before
        call(pr, 'keyring-status', want=krr2)
        call(pr, 'anchor-status', want=anr2)
        before = snapshot(pr)
        krr3 = kr(pr, 3, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        call(pr, 'keyring-update', krr3 + an(pr, None, krr3), want=None)
        assert snapshot(pr) == before
        ok('state-signed-by-revoked-key-fails-closed')

        # Version-domain separation: legacy HMAC, signed old magic, genuine
        # R29-A v3/R29-B v4, old managers on v6 state, orphan combinations and
        # new-manager rejection of an old R29-B domain.
        pl, _ = mkpair(base, 'legacy')
        publish(pl, A)
        publish_rc2(pl)
        krl = kr(pl, 1, [(1, SLOT_ACTIVE, pubA)])
        anl = an(pl, 1, krl)
        call(pl, 'keyring-bootstrap', krl + anl, want=krl)
        old_key = os.urandom(32)
        old_st, old_target = pl.stat(), (pl / A.DEST).stat()
        # Match legacy 120-byte R28 layout: magic, generation, profile id,
        # parent dev/ino, target dev/ino, target hash (88 body bytes).
        legacy1_body = struct.pack(
            '<8s6Q', MAGIC1, 1, 1, old_st.st_dev, old_st.st_ino,
            old_target.st_dev, old_target.st_ino) + bytes.fromhex(A.CHASH)
        assert len(legacy1_body) == 88, len(legacy1_body)
        legacy1 = legacy1_body + hmac.digest(old_key, legacy1_body, 'sha256')
        assert len(legacy1) == 120
        old_call(pl, 'activate', old_key, legacy1, want=legacy1, exe=OLD_C)
        assert (pl / STATE).read_bytes() == legacy1
        before = snapshot(pl)
        call(pl, 'status', want=None)
        call(pl, 'core-version', want=None)
        assert snapshot(pl) == before
        ok('v6-rejects-legacy-120-hmac-state')

        def legacy_body(p, magic, gen, current, previous=0):
            st = p.stat()
            cur, prev = profile_slot(p, current), profile_slot(p, previous)
            body = (magic + struct.pack('<Q', gen) + cur[:8] +
                    struct.pack('<QQ', st.st_dev, st.st_ino) +
                    cur[8:] + prev)
            assert len(body) == 144, len(body)
            return body

        v2 = (legacy_body(pl, MAGIC2, 1, 1) +
              hmac.digest(old_key, legacy_body(pl, MAGIC2, 1, 1), 'sha256'))
        assert len(v2) == 176
        write_state(pl, v2)
        old_call(pl, 'status', old_key, want=v2, exe=OLD_E)
        before = snapshot(pl)
        call(pl, 'status', want=None)
        call(pl, 'core-version', want=None)
        call(pl, 'activate', legacy1, want=None)
        call(pl, 'activate', v2, want=None)
        assert snapshot(pl) == before
        ok('v6-rejects-legacy-176-hmac-state-and-old-requests')

        old_magic_states = []
        gen_v3 = R29A_ORACLE.record(
            pl, 1, profile_slot(pl, 1), bytes(56))
        assert len(gen_v3) == 208 and R29A_ORACLE.verify(gen_v3)
        old_magic_states.append(('genuine-r29a-v3', gen_v3))
        old_magic_states.append((
            'signed-v4', record(pl, 1, 1, 0, key_id=1, key='A',
                                magic=MAGIC4)))
        for label, magic in (('signed-v3', MAGIC3), ('signed-v2', MAGIC2),
                             ('signed-v1', MAGIC1)):
            tok = sign(legacy_body(pl, magic, 1, 1), release_signer('A'))
            assert len(tok) == 208
            old_magic_states.append((label, tok))
        for label, tok in old_magic_states:
            write_state(pl, tok)
            before = snapshot(pl)
            call(pl, 'status', want=None)
            call(pl, 'core-version', want=None)
            assert snapshot(pl) == before
            ok('v6-rejects-legacy-' + label)

        remove_path(pl / STATE)
        valid_l = record(pl, 1, 1, 0, key_id=1, key='A')
        call(pl, 'activate', valid_l, want=valid_l)
        before = snapshot(pl)
        for cmd, data in (
            ('status', b''), ('core-version', b''), ('anchor-status', b''),
            ('activate', record(pl, 2, 2, 0, key_id=1, key='A')),
            ('rollback', record(pl, 2, 0, 0, key_id=1, key='A')),
        ):
            call(pl, cmd, data, want=None, exe=OLD_A)
            old_call(pl, cmd, old_key, data, want=None, exe=OLD_E)
            old_call(pl, cmd, old_key, data, want=None, exe=OLD_C)
            call(pl, cmd, data, want=None, exe=OLD_B)
            call(pl, cmd, data, want=None, exe=OLD_R29C)
        assert snapshot(pl) == before
        ok('old-managers-fail-closed-on-v6-state')
        before = snapshot(pl)
        call(pl, 'keyring-bootstrap', krl + anl, want=None)
        assert snapshot(pl) == before
        ok('bootstrap-rejected-with-existing-state')
        verify_trees(pl, 'legacy-domain-final')

        # New manager fails closed on an intact old R29-B keyring/state domain.
        pd, _ = mkpair(base, 'old-r29b-domain')
        publish(pd, A)
        publish_rc2(pd)
        old_kr = R29B_ORACLE.keyring_record(pd, 1, [
            (1, SLOT_ACTIVE, pubA)])
        call(pd, 'keyring-bootstrap', old_kr, want=old_kr, exe=OLD_B)
        old_tok = R29B_ORACLE.state_record(
            pd, 1, 1, release_signer('A'), profile_slot(pd, 1), bytes(56))
        call(pd, 'activate', old_tok, want=old_tok, exe=OLD_B)
        assert (pd / KEYRING).read_bytes() == old_kr
        assert (pd / STATE).read_bytes() == old_tok
        before = snapshot(pd)
        for cmd, data in (
            ('status', b''), ('keyring-status', b''), ('anchor-status', b''),
            ('core-version', b''), ('activate', record(pd, 2, 2, 0)),
            ('rollback', record(pd, 2, 0, 0)),
        ):
            call(pd, cmd, data, want=None)
        new_kr = kr(pd, 1, [(1, SLOT_ACTIVE, pubA)])
        new_req = new_kr + an(pd, 1, new_kr)
        call(pd, 'keyring-bootstrap', new_req, want=None)
        call(pd, 'keyring-update', new_req, want=None)
        assert snapshot(pd) == before
        assert (pd / KEYRING).read_bytes() == old_kr
        assert (pd / STATE).read_bytes() == old_tok
        call(pd, 'status', want=old_tok, exe=OLD_B)
        ok('new-manager-rejects-old-r29b-domain')
        verify_trees(pd, 'old-r29b-domain-final')

        # New manager fails closed on an intact old R29-C keyring/anchor/state
        # domain and all old managers fail closed on the R29-D domain.
        pc, _ = mkpair(base, 'old-r29c-domain')
        publish(pc, A)
        publish_rc2(pc)
        c_kr = R29C_ORACLE.keyring_record(pc, an_dir(pc), 1, [
            (1, SLOT_ACTIVE, pubA)])
        c_anchor = R29C_ORACLE.anchor_record(pc, an_dir(pc), 1, c_kr)
        call(pc, 'keyring-bootstrap', c_kr + c_anchor, want=c_kr,
             exe=OLD_R29C)
        c_state = R29C_ORACLE.state_record(
            pc, 1, 1, release_signer('A'), profile_slot(pc, 1), bytes(56))
        assert len(c_kr) == 304 and len(c_anchor) == 152
        assert len(c_state) == N
        call(pc, 'activate', c_state, want=c_state, exe=OLD_R29C)
        assert (pc / KEYRING).read_bytes() == c_kr
        assert (an_dir(pc) / ANCHOR).read_bytes() == c_anchor
        assert (pc / STATE).read_bytes() == c_state
        before = snapshot(pc)
        for cmd, data in (
            ('status', b''), ('keyring-status', b''), ('anchor-status', b''),
            ('core-version', b''), ('activate', record(pc, 2, 2, 0)),
            ('rollback', record(pc, 2, 0, 0)),
        ):
            call_exact(pc, cmd, data, want=None)
        new_kr_c = kr(pc, 1, [(1, SLOT_ACTIVE, pubA)])
        new_req_c = new_kr_c + an(pc, 1, new_kr_c)
        call(pc, 'keyring-bootstrap', new_req_c, want=None)
        call(pc, 'keyring-update', new_req_c, want=None)
        assert snapshot(pc) == before
        assert (pc / KEYRING).read_bytes() == c_kr
        assert (an_dir(pc) / ANCHOR).read_bytes() == c_anchor
        assert (pc / STATE).read_bytes() == c_state
        call(pc, 'status', want=c_state, exe=OLD_R29C)
        ok('new-manager-rejects-old-r29c-domain')
        verify_trees(pc, 'old-r29c-domain-final')

        # Orphan v6 state without keyring and fresh keyring update/manage.
        po, _ = mkpair(base, 'orphan')
        publish(po, A)
        orphan_tok = record(po, 1, 1, 0, key_id=1, key='A')
        write_state(po, orphan_tok)
        before = snapshot(po)
        call(po, 'status', want=None)
        call(po, 'core-version', want=None)
        call(po, 'keyring-status', want=None)
        call(po, 'anchor-status', want=None)
        orphan_req = kreq(po, 1, [(1, SLOT_ACTIVE, pubA)])
        call(po, 'keyring-bootstrap', orphan_req, want=None)
        call(po, 'keyring-update', orphan_req, want=None)
        assert snapshot(po) == before
        ok('state-without-keyring-and-keyring-without-state-refused')
        pn, _ = mkpair(base, 'nokr')
        before = snapshot(pn)
        pn_req = kreq(pn, 1, [(1, SLOT_ACTIVE, pubA)])
        call(pn, 'keyring-update', pn_req, want=None)
        call(pn, 'rollback', record(pn, 1, 0, 0, key_id=1, key='A'), want=None)
        assert snapshot(pn) == before
        ok('no-keyring-update-and-state-refused')

        # Orphan keyring without anchor and orphan anchor without keyring.
        pok, _ = mkpair(base, 'orphan-keyring')
        publish(pok, A)
        pok_kr = kr(pok, 1, [(1, SLOT_ACTIVE, pubA)])
        write_keyring_file(pok, pok_kr)
        before = snapshot(pok)
        for cmd in ('status', 'core-version', 'keyring-status',
                    'anchor-status'):
            call(pok, cmd, want=None)
        call(pok, 'keyring-update',
             pok_kr + an(pok, 2, kr(pok, 2, [(1, SLOT_ACTIVE, pubA)])),
             want=None)
        assert snapshot(pok) == before
        ok('keyring-without-anchor-fails-closed')
        poa, _ = mkpair(base, 'anchor-only')
        publish(poa, A)
        kr_unwritten = kr(poa, 1, [(1, SLOT_ACTIVE, pubA)])
        an_orphan = an(poa, 1, kr_unwritten)
        aq_orphan = an_dir(poa) / ANCHOR
        aq_orphan.write_bytes(an_orphan)
        aq_orphan.chmod(0o600)
        before = snapshot(poa)
        for cmd in ('status', 'core-version', 'keyring-status',
                    'anchor-status'):
            call(poa, cmd, want=None)
        call(poa, 'keyring-bootstrap', kr_unwritten + an_orphan, want=None)
        call(poa, 'keyring-update', kr_unwritten + an_orphan, want=None)
        assert snapshot(poa) == before
        ok('anchor-without-keyring-fails-closed')

        # Parent-only keyring rollback and anchor-only rollback are detected;
        # coordinated two-directory rollback remains out of scope.
        prb, _ = mkpair(base, 'rollback-domain')
        publish(prb, A)
        publish_rc2(prb)
        rk1 = kr(prb, 1, [(1, SLOT_ACTIVE, pubA)])
        ra1 = an(prb, 1, rk1)
        call(prb, 'keyring-bootstrap', rk1 + ra1, want=rk1)
        st1 = record(prb, 1, 1, 0, key_id=1, key='A')
        call(prb, 'activate', st1, want=st1)
        rk2 = kr(prb, 2, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        ra2 = an(prb, None, rk2)
        call(prb, 'keyring-update', rk2 + ra2, want=rk2)
        st2 = record(prb, 2, 2, 1, key_id=2, key='B')
        call(prb, 'upgrade', st2, want=st2)
        ra_cur = (an_dir(prb) / ANCHOR).read_bytes()
        before = snapshot(prb)
        write_keyring_file(prb, rk1)
        write_state(prb, st1)
        before = snapshot(prb)
        for cmd, data in (
            ('status', b''), ('keyring-status', b''), ('anchor-status', b''),
            ('core-version', b''), ('activate', record(prb, 3, 0, 0)),
        ):
            call(prb, cmd, data, want=None)
        assert snapshot(prb) == before
        ok('parent-only-keyring-state-rollback-detected')
        write_keyring_file(prb, rk2)
        write_state(prb, st2)
        call(prb, 'status', want=st2)
        before = snapshot(prb)
        write_anchor_file(prb, ra1)
        before = snapshot(prb)
        for cmd, data in (
            ('status', b''), ('keyring-status', b''), ('anchor-status', b''),
            ('core-version', b''), ('activate', record(prb, 3, 0, 0)),
        ):
            call(prb, cmd, data, want=None)
        assert snapshot(prb) == before
        ok('anchor-only-rollback-detected')
        write_anchor_file(prb, ra2)
        before = snapshot(prb)
        call(prb, 'status', want=None)
        assert snapshot(prb) == before
        ok('anchor-state-binding-rollback-detected')
        write_anchor_file(prb, ra_cur)
        call(prb, 'status', want=st2)
        call(prb, 'anchor-status', want=ra_cur)
        ok('rollback-domain-restored')
        verify_trees(prb, 'rollback-domain-final')

        # Individually valid older state under current active keyring with
        # anchor still binding newer state is refused; committed anchor
        # state-generation/hash/keyring binding mismatches also fail closed.
        psr, _ = mkpair(base, 'state-rollback')
        publish(psr, A)
        publish_rc2(psr)
        skr = kr(psr, 1, [(1, SLOT_ACTIVE, pubA)])
        sar = an(psr, 1, skr)
        call(psr, 'keyring-bootstrap', skr + sar, want=skr)
        ss1 = record(psr, 1, 1, 0, key_id=1, key='A')
        call(psr, 'activate', ss1, want=ss1)
        ss2 = record(psr, 2, 2, 1, key_id=1, key='A')
        call(psr, 'upgrade', ss2, want=ss2)
        san2 = (an_dir(psr) / ANCHOR).read_bytes()
        write_state(psr, ss1)
        before = snapshot(psr)
        for cmd, data in (
            ('status', b''), ('keyring-status', b''), ('anchor-status', b''),
            ('core-version', b''), ('activate', record(psr, 3, 1, 0)),
            ('rollback', record(psr, 3, 0, 0)),
        ):
            call_exact(psr, cmd, data, want=None)
        assert snapshot(psr) == before
        ok('individually-valid-state-rollback-detected')
        write_state(psr, ss2)
        call(psr, 'status', want=ss2)
        sgen2 = struct.unpack_from('<Q', ss2, 8)[0]
        san_seq = struct.unpack_from('<Q', san2, 8)[0]
        bad_committed = [
            ('state-gen-zero', raw_an_body(
                psr, san_seq, skr, state=ss2, sgen=0, shash=bytes(32))),
            ('state-gen-wrong', raw_an_body(
                psr, san_seq, skr, state=ss2, sgen=sgen2 + 1)),
            ('state-hash-flip', raw_an_body(
                psr, san_seq, skr, state=ss2,
                shash=bytes([1]) + bytes(31))),
            ('state-old-binding', raw_an_body(
                psr, san_seq, skr, state=ss1)),
            ('state-absent', raw_an_body(psr, san_seq, skr, state=None)),
            ('keyring-gen-two', raw_an_body(
                psr, san_seq, kr(psr, 2, [(1, SLOT_ACTIVE, pubA)]),
                state=ss2)),
        ]
        for label, body in bad_committed:
            write_anchor_file(psr, sign_root(body))
            before = snapshot(psr)
            for cmd, data in (
                ('status', b''), ('keyring-status', b''),
                ('anchor-status', b''), ('core-version', b''),
                ('activate', record(psr, 3, 1, 0)),
                ('rollback', record(psr, 3, 0, 0)),
            ):
                call_exact(psr, cmd, data, want=None)
            assert snapshot(psr) == before
            ok('committed-anchor-state-binding-' + label)
        write_anchor_file(psr, san2)
        call(psr, 'status', want=ss2)
        call(psr, 'anchor-status', want=san2)
        ok('committed-anchor-state-binding-restored')
        verify_trees(psr, 'state-rollback-final')

        # Pending root-signed anchor recovery: committed old anchor present,
        # read-only effective pending, next state mutation finalizes it.
        ppa, _ = mkpair(base, 'pending-anchor-state')
        publish(ppa, A)
        publish_rc2(ppa)
        pk1 = kr(ppa, 1, [(1, SLOT_ACTIVE, pubA)])
        pa1 = an(ppa, 1, pk1)
        call(ppa, 'keyring-bootstrap', pk1 + pa1, want=pk1)
        pst1 = record(ppa, 1, 1, 0, key_id=1, key='A')
        call(ppa, 'activate', pst1, want=pst1)
        pa_state1 = (an_dir(ppa) / ANCHOR).read_bytes()
        pk2 = kr(ppa, 2, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        pa2 = an(ppa, None, pk2)
        write_keyring_file(ppa, pk2)
        write_apending(ppa, pa2)
        assert (an_dir(ppa) / ANCHOR).read_bytes() == pa_state1
        before = snapshot(ppa)
        call(ppa, 'keyring-status', want=pk2)
        call(ppa, 'anchor-status', want=pa2)
        call(ppa, 'status', want=pst1)
        call(ppa, 'core-version', want=VERSION)
        assert snapshot(ppa) == before
        ok('pending-anchor-effective-readonly-with-old-committed')
        pst2 = record(ppa, 2, 0, 0, key_id=1, key='A')
        pst2_an = state_request(ppa, pst2)[N:]
        call(ppa, 'rollback', pst2, want=pst2)
        assert (an_dir(ppa) / ANCHOR).read_bytes() == pst2_an
        assert not (an_dir(ppa) / APENDING).exists()
        call(ppa, 'anchor-status', want=pst2_an)
        call(ppa, 'status', want=pst2)
        ok('pending-anchor-finalized-by-state-mutation')

        # Pending root-signed anchor finalized before staging next keyring
        # update.
        ppk, _ = mkpair(base, 'pending-anchor-keyring')
        publish(ppk, A)
        qk1 = kr(ppk, 1, [(1, SLOT_ACTIVE, pubA)])
        qa1 = an(ppk, 1, qk1)
        call(ppk, 'keyring-bootstrap', qk1 + qa1, want=qk1)
        qk2 = kr(ppk, 2, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        qa2 = an(ppk, None, qk2)
        write_keyring_file(ppk, qk2)
        write_apending(ppk, qa2)
        before = snapshot(ppk)
        call(ppk, 'keyring-status', want=qk2)
        call(ppk, 'anchor-status', want=qa2)
        call(ppk, 'status', want=b'EMPTY\n')
        assert snapshot(ppk) == before
        ok('pending-anchor-effective-readonly-before-update')
        qk3 = kr(ppk, 3, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_REVOKED, pubB)])
        qa3 = an(ppk, None, qk3)
        call(ppk, 'keyring-update', qk3 + qa3, want=qk3)
        assert (an_dir(ppk) / ANCHOR).read_bytes() == qa3
        assert not (an_dir(ppk) / APENDING).exists()
        call(ppk, 'anchor-status', want=qa3)
        call(ppk, 'keyring-status', want=qk3)
        ok('pending-anchor-finalized-by-keyring-update')

        # Pending anchor recovery when the committed anchor is absent.
        ppf, _ = mkpair(base, 'pending-anchor-absent')
        publish(ppf, A)
        fk1 = kr(ppf, 1, [(1, SLOT_ACTIVE, pubA)])
        fa1 = an(ppf, 1, fk1)
        call(ppf, 'keyring-bootstrap', fk1 + fa1, want=fk1)
        fk2 = kr(ppf, 2, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        fa2 = an(ppf, None, fk2)
        write_keyring_file(ppf, fk2)
        remove_path(an_dir(ppf) / ANCHOR)
        write_apending(ppf, fa2)
        before = snapshot(ppf)
        call(ppf, 'anchor-status', want=fa2)
        call(ppf, 'status', want=b'EMPTY\n')
        assert snapshot(ppf) == before
        fst = record(ppf, 1, 1, 0, key_id=1, key='A')
        fst_an = state_request(ppf, fst)[N:]
        call(ppf, 'activate', fst, want=fst)
        assert (an_dir(ppf) / ANCHOR).read_bytes() == fst_an
        assert not (an_dir(ppf) / APENDING).exists()
        call(ppf, 'anchor-status', want=fst_an)
        call(ppf, 'status', want=fst)
        ok('pending-anchor-recovers-missing-committed-anchor')

        # Mismatched committed anchor requires pending anchor with strictly
        # greater sequence and exact keyring binding; unsafe residue fails.
        pseq, _ = mkpair(base, 'pending-anchor-seq')
        publish(pseq, A)
        sk1 = kr(pseq, 1, [(1, SLOT_ACTIVE, pubA)])
        sa1 = an(pseq, 1, sk1)
        call(pseq, 'keyring-bootstrap', sk1 + sa1, want=sk1)
        sk2 = kr(pseq, 2, [(1, SLOT_ACTIVE, pubA),
                          (2, SLOT_ACTIVE, pubB)])
        write_keyring_file(pseq, sk2)
        sa_low = an(pseq, 1, sk2)
        write_apending(pseq, sa_low)
        before = snapshot(pseq)
        call(pseq, 'status', want=None)
        call(pseq, 'keyring-status', want=None)
        call(pseq, 'anchor-status', want=None)
        assert snapshot(pseq) == before
        ok('pending-anchor-not-higher-than-committed-refused')
        for label, data in (
            ('magic', raw_an_body(pseq, 2, sk2, magic=b'PZDBAN00')),
            ('kgen', raw_an_body(pseq, 2, sk2, kgen=1)),
            ('khash', raw_an_body(pseq, 2, sk2,
                                  khash=bytes([1]) + bytes(31))),
            ('seq-zero', raw_an_body(pseq, 0, sk2)),
        ):
            write_apending(pseq, sign_root(data))
            before = snapshot(pseq)
            call(pseq, 'status', want=None)
            call(pseq, 'anchor-status', want=None)
            assert snapshot(pseq) == before
            ok('pending-anchor-invalid-' + label)
        effective_an = an(pseq, 2, sk2)
        write_apending(pseq, effective_an)
        call(pseq, 'anchor-status', want=effective_an)
        call(pseq, 'keyring-status', want=sk2)
        call(pseq, 'status', want=b'EMPTY\n')
        ok('pending-anchor-higher-sequence-effective')
        for label, maker in (
            ('symlink', lambda q: q.symlink_to('/dev/null')),
            ('directory', lambda q: q.mkdir(mode=0o700)),
            ('mode', lambda q: (q.write_bytes(b'x'), q.chmod(0o644))),
            ('oversize', lambda q: (q.write_bytes(bytes(AN_N + 1)),
                                     q.chmod(0o600))),
        ):
            qa = an_dir(pseq) / APENDING
            remove_path(qa)
            maker(qa)
            before = snapshot(pseq)
            call(pseq, 'status', want=None)
            call(pseq, 'anchor-status', want=None)
            assert snapshot(pseq) == before
            ok('pending-anchor-unsafe-readonly-' + label)
            remove_path(qa)

        # Pending anchor state-binding mismatches fail closed; exact binding
        # to current keyring and state is accepted read-only and finalized by
        # the next authenticated state mutation.
        ppsm, _ = mkpair(base, 'pending-anchor-state-binding')
        publish(ppsm, A)
        publish_rc2(ppsm)
        mk1 = kr(ppsm, 1, [(1, SLOT_ACTIVE, pubA)])
        ma1 = an(ppsm, 1, mk1)
        call(ppsm, 'keyring-bootstrap', mk1 + ma1, want=mk1)
        ms1 = record(ppsm, 1, 1, 0, key_id=1, key='A')
        call(ppsm, 'activate', ms1, want=ms1)
        mk2 = kr(ppsm, 2, [(1, SLOT_ACTIVE, pubA),
                           (2, SLOT_ACTIVE, pubB)])
        write_keyring_file(ppsm, mk2)
        mseq = next_anchor_seq(ppsm)
        good_pending = sign_root(raw_an_body(ppsm, mseq, mk2, state=ms1))
        for label, body in (
            ('state-absent', raw_an_body(ppsm, mseq, mk2, state=None)),
            ('state-gen-wrong', raw_an_body(
                ppsm, mseq, mk2, state=ms1,
                sgen=struct.unpack_from('<Q', ms1, 8)[0] + 1)),
            ('state-hash-flip', raw_an_body(
                ppsm, mseq, mk2, state=ms1,
                shash=bytes([1]) + bytes(31))),
            ('khash-flip', raw_an_body(
                ppsm, mseq, mk2, state=ms1, khash=bytes([1]) + bytes(31))),
        ):
            write_apending(ppsm, sign_root(body))
            before = snapshot(ppsm)
            call(ppsm, 'status', want=None)
            call(ppsm, 'keyring-status', want=None)
            call(ppsm, 'anchor-status', want=None)
            assert snapshot(ppsm) == before
            ok('pending-anchor-state-binding-' + label)
        write_apending(ppsm, good_pending)
        before = snapshot(ppsm)
        call(ppsm, 'anchor-status', want=good_pending)
        call(ppsm, 'keyring-status', want=mk2)
        call(ppsm, 'status', want=ms1)
        assert snapshot(ppsm) == before
        ok('pending-anchor-state-binding-effective-readonly')
        ms2 = record(ppsm, 2, 0, 0, key_id=1, key='A')
        req2 = state_request(ppsm, ms2)
        call(ppsm, 'rollback', req2, want=ms2)
        assert (an_dir(ppsm) / ANCHOR).read_bytes() == req2[N:]
        assert not (an_dir(ppsm) / APENDING).exists()
        assert (ppsm / STATE).read_bytes() == ms2
        ok('pending-anchor-state-binding-finalized')

        # Orphan anchor-pending with no keyring: authenticated bootstrap cleans
        # bounded private residue; unsafe residue blocks bootstrap intact.
        porph, _ = mkpair(base, 'orphan-apending')
        publish(porph, A)
        okr = kr(porph, 1, [(1, SLOT_ACTIVE, pubA)])
        oan = an(porph, 1, okr)
        write_apending(porph, b'valid-orphan-residue')
        call(porph, 'keyring-bootstrap', okr + oan, want=okr)
        assert not (an_dir(porph) / APENDING).exists()
        assert (an_dir(porph) / ANCHOR).read_bytes() == oan
        ok('orphan-pending-anchor-cleaned-after-bootstrap-auth')
        porph2, _ = mkpair(base, 'orphan-apending-unsafe')
        publish(porph2, A)
        okr2 = kr(porph2, 1, [(1, SLOT_ACTIVE, pubA)])
        oan2 = an(porph2, 1, okr2)
        qa = an_dir(porph2) / APENDING
        qa.symlink_to('/dev/null')
        before = snapshot(porph2)
        call(porph2, 'keyring-bootstrap', okr2 + oan2, want=None)
        assert snapshot(porph2) == before
        ok('unsafe-orphan-pending-anchor-blocks-bootstrap')
        remove_path(qa)

        # Explicit contention on parent and anchor locks independently.
        lock_contention(ppk, ppk, 'parent-directory')
        lock_contention(ppk, an_dir(ppk), 'anchor-directory')


        # Real probe layout binaries: SIGKILL checkpoints, lock contention,
        # failed fsync and syscall denial for keyring, anchor and state commits.
        probes = {}
        probedir = base / 'probes'
        probedir.mkdir(mode=0o700)
        for name in (POINTS + KR_POINTS + AN_POINTS + SA_POINTS + FAIL_POINTS):
            path = probedir / ('dbes-transition-keyring-' + name)
            path.write_bytes(probe_layout(name))
            path.chmod(0o755)
            probes[name] = path

        pre_commit_points = set(KR_POINTS[:4] + AN_POINTS[:3])
        after_kr_points = set(KR_POINTS[4:] + (AN_POINTS[3],))
        after_all_points = set(AN_POINTS[4:])

        # Keyring+anchor bootstrap probe checkpoints on fresh parents.
        for point in KR_POINTS + AN_POINTS:
            sb, _ = mkpair(base, 'krboot-' + point)
            tok = kr(sb, 1, [(1, SLOT_ACTIVE, pubA)])
            ta = an(sb, 1, tok)
            stopped(sb, probes[point], 'keyring-bootstrap', tok + ta)
            ok('SIGKILL-keyring-bootstrap-' + point)
            ok('LOCK-contended-keyring-bootstrap-' + point)
            if point in pre_commit_points:
                assert not (sb / KEYRING).exists()
                assert not (an_dir(sb) / ANCHOR).exists()
                assert (sb / KPENDING).exists()
                call(sb, 'keyring-bootstrap', tok + ta, want=tok)
                assert (sb / KEYRING).read_bytes() == tok
                assert (an_dir(sb) / ANCHOR).read_bytes() == ta
                assert not (sb / KPENDING).exists()
                assert not (an_dir(sb) / APENDING).exists()
            elif point in after_kr_points:
                assert (sb / KEYRING).read_bytes() == tok
                assert not (sb / KPENDING).exists()
                assert not (an_dir(sb) / ANCHOR).exists()
                assert (an_dir(sb) / APENDING).read_bytes() == ta
                call(sb, 'keyring-status', want=tok)
                call(sb, 'anchor-status', want=ta)
                call(sb, 'status', want=b'EMPTY\n')
                before = snapshot(sb)
                call(sb, 'keyring-bootstrap', tok + ta, want=None)
                assert snapshot(sb) == before
                nk = kr(sb, 2, [(1, SLOT_ACTIVE, pubA)])
                na = an(sb, 2, nk)
                call(sb, 'keyring-update', nk + na, want=nk)
                assert (sb / KEYRING).read_bytes() == nk
                assert (an_dir(sb) / ANCHOR).read_bytes() == na
                assert not (sb / KPENDING).exists()
                assert not (an_dir(sb) / APENDING).exists()
            else:
                assert point in after_all_points
                assert (sb / KEYRING).read_bytes() == tok
                assert (an_dir(sb) / ANCHOR).read_bytes() == ta
                assert not (sb / KPENDING).exists()
                assert not (an_dir(sb) / APENDING).exists()
                call(sb, 'keyring-status', want=tok)
                call(sb, 'anchor-status', want=ta)
                call(sb, 'status', want=b'EMPTY\n')
                before = snapshot(sb)
                call(sb, 'keyring-bootstrap', tok + ta, want=None)
                assert snapshot(sb) == before
                nk = kr(sb, 2, [(1, SLOT_ACTIVE, pubA)])
                na = an(sb, 2, nk)
                call(sb, 'keyring-update', nk + na, want=nk)
                assert (sb / KEYRING).read_bytes() == nk
                assert (an_dir(sb) / ANCHOR).read_bytes() == na
            ok('recover-keyring-bootstrap-' + point)

        # Bootstrap file/parent fsync failures for keyring and anchor staging.
        kbff, _ = mkpair(base, 'krboot-fail-keyring-file-sync')
        tok = kr(kbff, 1, [(1, SLOT_ACTIVE, pubA)])
        ta = an(kbff, 1, tok)
        call(kbff, 'keyring-bootstrap', tok + ta,
             exe=probes['fail-keyring-file-sync'], want=None)
        assert not (kbff / KEYRING).exists()
        assert (kbff / KPENDING).read_bytes() == tok
        assert not (an_dir(kbff) / ANCHOR).exists()
        assert not (an_dir(kbff) / APENDING).exists()
        ok('fail-keyring-file-sync-bootstrap')
        call(kbff, 'keyring-bootstrap', tok + ta, want=tok)
        assert not (kbff / KPENDING).exists()
        assert (an_dir(kbff) / ANCHOR).read_bytes() == ta
        ok('retry-bootstrap-after-keyring-file-sync-failure')

        kbaf = base / 'krboot-fail-anchor-file-sync'
        kbaf, _ = mkpair(base, 'krboot-fail-anchor-file-sync')
        tok = kr(kbaf, 1, [(1, SLOT_ACTIVE, pubA)])
        ta = an(kbaf, 1, tok)
        call(kbaf, 'keyring-bootstrap', tok + ta,
             exe=probes['fail-anchor-file-sync'], want=None)
        assert not (kbaf / KEYRING).exists()
        assert (kbaf / KPENDING).read_bytes() == tok
        assert not (an_dir(kbaf) / ANCHOR).exists()
        assert (an_dir(kbaf) / APENDING).read_bytes() == ta
        ok('fail-anchor-file-sync-bootstrap')
        call(kbaf, 'keyring-bootstrap', tok + ta, want=tok)
        assert not (kbaf / KPENDING).exists()
        assert not (an_dir(kbaf) / APENDING).exists()
        assert (an_dir(kbaf) / ANCHOR).read_bytes() == ta
        ok('retry-bootstrap-after-anchor-file-sync-failure')

        kbfp = base / 'krboot-fail-keyring-parent-sync'
        kbfp, _ = mkpair(base, 'krboot-fail-keyring-parent-sync')
        tok = kr(kbfp, 1, [(1, SLOT_ACTIVE, pubA)])
        ta = an(kbfp, 1, tok)
        call(kbfp, 'keyring-bootstrap', tok + ta,
             exe=probes['fail-keyring-parent-sync'], want=None)
        assert (kbfp / KEYRING).read_bytes() == tok
        assert not (an_dir(kbfp) / ANCHOR).exists()
        assert (an_dir(kbfp) / APENDING).read_bytes() == ta
        assert not (kbfp / KPENDING).exists()
        call(kbfp, 'keyring-status', want=tok)
        call(kbfp, 'anchor-status', want=ta)
        call(kbfp, 'status', want=b'EMPTY\n')
        before = snapshot(kbfp)
        call(kbfp, 'keyring-bootstrap', tok + ta, want=None)
        assert snapshot(kbfp) == before
        nk = kr(kbfp, 2, [(1, SLOT_ACTIVE, pubA)])
        na = an(kbfp, 2, nk)
        call(kbfp, 'keyring-update', nk + na, want=nk)
        assert (an_dir(kbfp) / ANCHOR).read_bytes() == na
        assert not (an_dir(kbfp) / APENDING).exists()
        ok('fail-keyring-parent-sync-bootstrap-and-recover')

        kbap = base / 'krboot-fail-anchor-parent-sync'
        kbap, _ = mkpair(base, 'krboot-fail-anchor-parent-sync')
        tok = kr(kbap, 1, [(1, SLOT_ACTIVE, pubA)])
        ta = an(kbap, 1, tok)
        call(kbap, 'keyring-bootstrap', tok + ta,
             exe=probes['fail-anchor-parent-sync'], want=None)
        assert (kbap / KEYRING).read_bytes() == tok
        assert (an_dir(kbap) / ANCHOR).read_bytes() == ta
        assert not (kbap / KPENDING).exists()
        assert not (an_dir(kbap) / APENDING).exists()
        call(kbap, 'keyring-status', want=tok)
        call(kbap, 'anchor-status', want=ta)
        call(kbap, 'status', want=b'EMPTY\n')
        before = snapshot(kbap)
        call(kbap, 'keyring-bootstrap', tok + ta, want=None)
        assert snapshot(kbap) == before
        nk = kr(kbap, 2, [(1, SLOT_ACTIVE, pubA)])
        na = an(kbap, 2, nk)
        call(kbap, 'keyring-update', nk + na, want=nk)
        assert (an_dir(kbap) / ANCHOR).read_bytes() == na
        ok('fail-anchor-parent-sync-bootstrap-and-recover')

        # Sequential keyring+anchor update probe checkpoints on one parent.
        kup, _ = mkpair(base, 'krupdate-faults')
        kr_base = kr(kup, 1, [(1, SLOT_ACTIVE, pubA)])
        an_base = an(kup, 1, kr_base)
        call(kup, 'keyring-bootstrap', kr_base + an_base, want=kr_base)
        gk = 1
        for point in KR_POINTS + AN_POINTS:
            newtok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
            newan = an(kup, gk + 1, newtok)
            newreq = newtok + newan
            stopped(kup, probes[point], 'keyring-update', newreq)
            ok('SIGKILL-keyring-update-' + point)
            ok('LOCK-contended-keyring-update-' + point)
            if point in pre_commit_points:
                assert (kup / KEYRING).read_bytes() == kr_base
                assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
                call(kup, 'keyring-update', newreq, want=newtok)
                assert (kup / KEYRING).read_bytes() == newtok
                assert (an_dir(kup) / ANCHOR).read_bytes() == newan
                assert not (kup / KPENDING).exists()
                assert not (an_dir(kup) / APENDING).exists()
                gk += 1
                kr_base, an_base = newtok, newan
            elif point in after_kr_points:
                assert (kup / KEYRING).read_bytes() == newtok
                assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
                assert (an_dir(kup) / APENDING).read_bytes() == newan
                assert not (kup / KPENDING).exists()
                call(kup, 'keyring-status', want=newtok)
                call(kup, 'anchor-status', want=newan)
                before = snapshot(kup)
                call(kup, 'keyring-update', newreq, want=None)
                assert snapshot(kup) == before
                nk = kr(kup, gk + 2, [(1, SLOT_ACTIVE, pubA)])
                na = an(kup, gk + 2, nk)
                call(kup, 'keyring-update', nk + na, want=nk)
                assert (kup / KEYRING).read_bytes() == nk
                assert (an_dir(kup) / ANCHOR).read_bytes() == na
                assert not (kup / KPENDING).exists()
                assert not (an_dir(kup) / APENDING).exists()
                gk += 2
                kr_base, an_base = nk, na
            else:
                assert point in after_all_points
                assert (kup / KEYRING).read_bytes() == newtok
                assert (an_dir(kup) / ANCHOR).read_bytes() == newan
                assert not (kup / KPENDING).exists()
                assert not (an_dir(kup) / APENDING).exists()
                call(kup, 'keyring-status', want=newtok)
                call(kup, 'anchor-status', want=newan)
                before = snapshot(kup)
                call(kup, 'keyring-update', newreq, want=None)
                assert snapshot(kup) == before
                nk = kr(kup, gk + 2, [(1, SLOT_ACTIVE, pubA)])
                na = an(kup, gk + 2, nk)
                call(kup, 'keyring-update', nk + na, want=nk)
                assert (kup / KEYRING).read_bytes() == nk
                assert (an_dir(kup) / ANCHOR).read_bytes() == na
                gk += 2
                kr_base, an_base = nk, na
            ok('recover-keyring-update-' + point)

        # Keyring/anchor update fsync failure probes.
        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan,
             exe=probes['fail-keyring-file-sync'], want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (kup / KPENDING).read_bytes() == tok
        assert not (an_dir(kup) / APENDING).exists()
        ok('fail-keyring-file-sync-update')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan
        assert not (kup / KPENDING).exists()

        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan,
             exe=probes['fail-anchor-file-sync'], want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (kup / KPENDING).read_bytes() == tok
        assert (an_dir(kup) / APENDING).read_bytes() == tan
        ok('fail-anchor-file-sync-update')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan
        assert not (kup / KPENDING).exists()
        assert not (an_dir(kup) / APENDING).exists()

        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan,
             exe=probes['fail-keyring-parent-sync'], want=None)
        assert (kup / KEYRING).read_bytes() == tok
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (an_dir(kup) / APENDING).read_bytes() == tan
        ok('fail-keyring-parent-sync-update')
        before = snapshot(kup)
        call(kup, 'keyring-update', tok + tan, want=None)
        assert snapshot(kup) == before
        nk = kr(kup, gk + 2, [(1, SLOT_ACTIVE, pubA)])
        na = an(kup, gk + 2, nk)
        call(kup, 'keyring-update', nk + na, want=nk)
        gk += 2
        kr_base, an_base = nk, na
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert not (an_dir(kup) / APENDING).exists()
        ok('recover-keyring-parent-sync-update')

        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan,
             exe=probes['fail-anchor-parent-sync'], want=None)
        assert (kup / KEYRING).read_bytes() == tok
        assert (an_dir(kup) / ANCHOR).read_bytes() == tan
        assert not (kup / KPENDING).exists()
        assert not (an_dir(kup) / APENDING).exists()
        ok('fail-anchor-parent-sync-update')
        before = snapshot(kup)
        call(kup, 'keyring-update', tok + tan, want=None)
        assert snapshot(kup) == before
        nk = kr(kup, gk + 2, [(1, SLOT_ACTIVE, pubA)])
        na = an(kup, gk + 2, nk)
        call(kup, 'keyring-update', nk + na, want=nk)
        gk += 2
        kr_base, an_base = nk, na
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        ok('recover-anchor-parent-sync-update')

        # Rename and unlink denial on keyring/anchor update.
        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan, pre=lambda: deny(316),
             want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (kup / KPENDING).read_bytes() == tok
        assert (an_dir(kup) / APENDING).read_bytes() == tan
        ok('rename-denied-keyring-update')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan

        write_kpending(kup, b'residue')
        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan, pre=lambda: deny(263),
             want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (kup / KPENDING).read_bytes() == b'residue'
        assert not (an_dir(kup) / APENDING).exists()
        ok('unlink-denied-keyring-pending-cleanup')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan

        write_apending(kup, b'residue')
        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan, pre=lambda: deny(263),
             want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (an_dir(kup) / APENDING).read_bytes() == b'residue'
        ok('unlink-denied-anchor-pending-cleanup')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan

        tok = kr(kup, gk + 1, [(1, SLOT_ACTIVE, pubA)])
        tan = an(kup, gk + 1, tok)
        call(kup, 'keyring-update', tok + tan, pre=lambda: deny(74),
             want=None)
        assert (kup / KEYRING).read_bytes() == kr_base
        assert (an_dir(kup) / ANCHOR).read_bytes() == an_base
        assert (kup / KPENDING).read_bytes() == tok
        assert not (an_dir(kup) / APENDING).exists()
        ok('fsync-denied-keyring-update')
        call(kup, 'keyring-update', tok + tan, want=tok)
        gk += 1
        kr_base, an_base = tok, tan
        call(kup, 'keyring-status', pre=lambda: deny(316, 263, 74),
             want=kr_base)
        call(kup, 'anchor-status', pre=lambda: deny(316, 263, 74),
             want=an_base)
        call(kup, 'status', pre=lambda: deny(316, 263, 74),
             want=b'EMPTY\n')
        ok('keyring-anchor-status-readonly-syscalls')
        assert not (kup / KPENDING).exists()
        assert not (an_dir(kup) / APENDING).exists()

        # State transitions: SIGKILL/probe checkpoints and lock contention.
        pp, _ = mkpair(base, 'faults')
        publish(pp, A)
        publish_rc2(pp)
        krf = kr(pp, 1, [(1, SLOT_ACTIVE, pubA)])
        anf = an(pp, 1, krf)
        call(pp, 'keyring-bootstrap', krf + anf, want=krf)
        init = record(pp, 1, 1, 0)
        call(pp, 'activate', init, want=init)
        g = 1
        base_tok = record(pp, 2, 0, 0)
        call(pp, 'rollback', base_tok, want=base_tok)
        g = 2
        state_pre_points = set(POINTS[:4] + SA_POINTS[:3])
        state_after_state_points = set(POINTS[4:] + (SA_POINTS[3],))
        state_after_all_points = set(SA_POINTS[4:])

        def state_probe(cmd, tok, point):
            old_bytes = (pp / STATE).read_bytes()
            req = state_request(pp, tok)
            new_an = req[N:]
            stopped(pp, probes[point], cmd, req)
            ok('SIGKILL-' + cmd + '-' + point)
            ok('LOCK-contended-' + cmd + '-' + point)
            if point in state_pre_points:
                assert (pp / STATE).read_bytes() == old_bytes, (cmd, point)
                assert (pp / PENDING).exists()
                if point != 'created':
                    assert (pp / PENDING).read_bytes() == tok
                if point in POINTS[:3]:
                    assert not (an_dir(pp) / APENDING).exists(), (cmd, point)
                else:
                    assert (an_dir(pp) / APENDING).exists()
                call(pp, cmd, req, want=tok)
                assert (pp / STATE).read_bytes() == tok
                assert not (pp / PENDING).exists()
                assert not (an_dir(pp) / APENDING).exists()
                assert (an_dir(pp) / ANCHOR).read_bytes() == new_an
            elif point in state_after_state_points:
                assert (pp / STATE).read_bytes() == tok
                assert not (pp / PENDING).exists()
                assert (an_dir(pp) / APENDING).read_bytes() == new_an
                call(pp, cmd, tok, want=None)
                assert (pp / STATE).read_bytes() == tok
                call(pp, 'status', want=tok)
            else:
                assert point in state_after_all_points
                assert (pp / STATE).read_bytes() == tok
                assert not (pp / PENDING).exists()
                assert not (an_dir(pp) / APENDING).exists()
                assert (an_dir(pp) / ANCHOR).read_bytes() == new_an
                call(pp, cmd, tok, want=None)
                assert (pp / STATE).read_bytes() == tok
                call(pp, 'status', want=tok)
            ok('recover-' + cmd + '-' + point)

        old_state = snapshot(pp)
        for point in POINTS + SA_POINTS:
            tok = record(pp, g + 1, 1, 0)
            state_probe('activate', tok, point)
            g += 1
            base_tok = tok
            tok2 = record(pp, g + 1, 2, 1)
            state_probe('upgrade', tok2, point)
            g += 1
            base_tok = tok2
            tok3 = record(pp, g + 1, 1, 0)
            state_probe('rollback', tok3, point)
            g += 1
            base_tok = tok3
            tok4 = record(pp, g + 1, 0, 0)
            call(pp, 'rollback', tok4, want=tok4)
            g += 1
            base_tok = tok4
            old_state = snapshot(pp)
            assert (pp / STATE).read_bytes() == tok4 and not (pp / PENDING).exists()
            assert not (an_dir(pp) / APENDING).exists()

        # Failed file fsync leaves old state + bounded pending residue.
        probe_fs = probes['fail-file-sync']
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        tok = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok)
        call(pp, 'activate', tok, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('fail-file-sync-activate')
        call(pp, 'activate', req, want=tok)
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        g += 1
        base_tok = tok
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        tok2 = record(pp, g + 1, 2, 1)
        req = state_request(pp, tok2)
        call(pp, 'upgrade', tok2, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok2
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('fail-file-sync-upgrade')
        call(pp, 'upgrade', req, want=tok2)
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        g += 1
        base_tok = tok2
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        tok3 = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok3)
        call(pp, 'rollback', tok3, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok3
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('fail-file-sync-rollback')
        call(pp, 'rollback', req, want=tok3)
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        g += 1
        base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok4, want=tok4)
        g += 1
        base_tok = tok4
        assert not (pp / PENDING).exists()
        assert not (an_dir(pp) / APENDING).exists()

        # Failed state-anchor file fsync leaves synced state pending and
        # bounded anchor pending residue, then retry commits both atomically.
        probe_safs = probes['fail-state-anchor-file-sync']
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        tok = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok)
        call(pp, 'activate', tok, exe=probe_safs, want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok
        assert (an_dir(pp) / APENDING).read_bytes() == req[N:]
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('fail-state-anchor-file-sync-activate')
        call(pp, 'activate', req, want=tok)
        assert (pp / STATE).read_bytes() == tok
        assert not (pp / PENDING).exists()
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        ok('retry-after-state-anchor-file-sync-failure')
        g += 1
        base_tok = tok
        tok2 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok2, want=tok2)
        g += 1
        base_tok = tok2

        # Failed parent fsync: state committed, anchor pending, command fails.
        probe_ps = probes['fail-parent-sync']
        tok = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok)
        call(pp, 'activate', tok, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok
        assert not (pp / PENDING).exists()
        assert (an_dir(pp) / APENDING).read_bytes() == req[N:]
        assert (an_dir(pp) / ANCHOR).read_bytes() != req[N:]
        call(pp, 'activate', tok, want=None)
        assert (pp / STATE).read_bytes() == tok
        call(pp, 'status', want=tok)
        ok('fail-parent-sync-activate')
        g += 1
        base_tok = tok
        tok2 = record(pp, g + 1, 2, 1)
        req2 = state_request(pp, tok2)
        call(pp, 'upgrade', tok2, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok2
        assert not (pp / PENDING).exists()
        assert (an_dir(pp) / APENDING).read_bytes() == req2[N:]
        call(pp, 'upgrade', tok2, want=None)
        call(pp, 'status', want=tok2)
        ok('fail-parent-sync-upgrade')
        g += 1
        base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        req3 = state_request(pp, tok3)
        call(pp, 'rollback', tok3, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok3
        assert not (pp / PENDING).exists()
        assert (an_dir(pp) / APENDING).read_bytes() == req3[N:]
        call(pp, 'rollback', tok3, want=None)
        call(pp, 'status', want=tok3)
        ok('fail-parent-sync-rollback')
        g += 1
        base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        req4 = state_request(pp, tok4)
        call(pp, 'rollback', tok4, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok4
        assert not (pp / PENDING).exists()
        assert (an_dir(pp) / APENDING).read_bytes() == req4[N:]
        call(pp, 'rollback', tok4, want=None)
        call(pp, 'status', want=tok4)
        ok('fail-parent-sync-deactivate')
        g += 1
        base_tok = tok4
        # Next authenticated state mutation finalizes pending anchor residue.
        tok5 = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok5, want=tok5)
        assert (pp / STATE).read_bytes() == tok5
        assert not (pp / PENDING).exists()
        assert not (an_dir(pp) / APENDING).exists()
        call(pp, 'anchor-status',
             want=(an_dir(pp) / ANCHOR).read_bytes())
        ok('state-mutation-finalizes-parent-sync-pending-anchor')
        g += 1
        base_tok = tok5
        tok6 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok6, want=tok6)
        g += 1
        base_tok = tok6
        assert not (an_dir(pp) / APENDING).exists()

        # Failed state-anchor parent fsync: both state and anchor committed,
        # command reports failure; retry is refused as duplicate generation.
        probe_saps = probes['fail-state-anchor-parent-sync']
        tok = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok)
        call(pp, 'activate', tok, exe=probe_saps, want=None)
        assert (pp / STATE).read_bytes() == tok
        assert not (pp / PENDING).exists()
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        call(pp, 'activate', tok, want=None)
        call(pp, 'status', want=tok)
        call(pp, 'anchor-status', want=req[N:])
        ok('fail-state-anchor-parent-sync-activate')
        g += 1
        base_tok = tok
        tok2 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok2, want=tok2)
        g += 1
        base_tok = tok2

        # Rename denied after valid pending writes: state and anchor pending
        # both remain; authenticated retry commits both and cleans residue.
        tok = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok)
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        call(pp, 'activate', tok, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok
        assert (an_dir(pp) / APENDING).read_bytes() == req[N:]
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('rename-denied-activate')
        call(pp, 'activate', req, want=tok)
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        assert not (an_dir(pp) / APENDING).exists()
        g += 1
        base_tok = tok
        tok2 = record(pp, g + 1, 2, 1)
        req = state_request(pp, tok2)
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        call(pp, 'upgrade', tok2, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok2
        assert (an_dir(pp) / APENDING).read_bytes() == req[N:]
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('rename-denied-upgrade')
        call(pp, 'upgrade', req, want=tok2)
        g += 1
        base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        req = state_request(pp, tok3)
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        call(pp, 'rollback', tok3, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok3
        assert (an_dir(pp) / APENDING).read_bytes() == req[N:]
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('rename-denied-rollback')
        call(pp, 'rollback', req, want=tok3)
        assert (an_dir(pp) / ANCHOR).read_bytes() == req[N:]
        g += 1
        base_tok = tok3

        # Read-only status avoids mutation syscalls while active.
        cur_an = (an_dir(pp) / ANCHOR).read_bytes()
        call(pp, 'status', pre=lambda: deny(316, 263, 74), want=base_tok)
        call(pp, 'keyring-status', pre=lambda: deny(316, 263, 74),
             want=krf)
        call(pp, 'anchor-status', pre=lambda: deny(316, 263, 74), want=cur_an)
        ok('status-readonly-syscalls')
        deact = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', deact, want=deact)
        g += 1
        base_tok = deact
        write_pending(pp, b'residue')
        tok = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok, pre=lambda: deny(263), want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == b'residue'
        assert not (an_dir(pp) / APENDING).exists()
        ok('unlink-denied-state-pending-cleanup')
        call(pp, 'activate', tok, want=tok)
        g += 1
        base_tok = tok
        old_an = (an_dir(pp) / ANCHOR).read_bytes()
        tok2 = record(pp, g + 1, 2, 1)
        req = state_request(pp, tok2)
        call(pp, 'upgrade', tok2, pre=lambda: deny(74), want=None)
        assert (pp / STATE).read_bytes() == base_tok
        assert (pp / PENDING).read_bytes() == tok2
        assert not (an_dir(pp) / APENDING).exists()
        assert (an_dir(pp) / ANCHOR).read_bytes() == old_an
        ok('fsync-denied-state-transition')
        call(pp, 'upgrade', req, want=tok2)
        g += 1
        base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        call(pp, 'rollback', tok3, want=tok3)
        g += 1
        base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok4, want=tok4)
        g += 1
        base_tok = tok4
        assert not (pp / PENDING).exists()
        assert not (an_dir(pp) / APENDING).exists()
        verify_trees(pp, 'faults-final')

    with pathlib.Path(dest).open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['case', 'result'])
        w.writerows(rows)
    print(len(rows), 'anchored keyring v6 failure/recovery checks passed')


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else R / 'run/recovery-cases.csv')







