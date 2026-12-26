"""External failure, interruption and recovery acceptance for signed v3 state.

Runs only against disposable local parent directories. Native manager/probe
bytes come from the literal layout; no compiler or assembler is used.

The active-Core checks use a kernel Landlock read policy that permits only the
private parent, empty work directory, manager and declared dynamic runtime
libraries/cache while denying procfs and unrelated host files. They are not a
claim of a fresh chroot/user-namespace pass.
"""
import csv, fcntl, hmac, importlib.util, os, pathlib, shutil, signal, stat, struct
import subprocess as sp, sys, tempfile, time
from oracle import PUBKEY, sign, signer
from layout import layout as probe_layout

R = pathlib.Path(__file__).resolve().parent
ROOT = R.parent

def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

C = _load('r28e/catalog.py', '_r29a_catalog')
R28E = C.R
A = C.A
V1 = C.load('r28a/verify_release.py', '_r29a_v1')
V2 = C.load('r28e/verify_release.py', '_r29a_v2')
TRANS = R / 'dbes-transition-pk'
OLD_C = ROOT / 'r28c/dbes-activate'
OLD_E = ROOT / 'r28e/dbes-transition'
STATE = '.pz-dbes-active-v1'
PENDING = '.pz-dbes-active-pending-v1'
MAGIC, MAGIC1, MAGIC2 = b'PZDBAC03', b'PZDBAC01', b'PZDBAC02'
N, BODY = 208, 144
VERSION = b'Project Zero DBES Core 1.0.0-lab linux-x86_64\n'
ENV = {'PATH': '/usr/sbin:/usr/bin:/sbin:/bin'}
PROFILES = {1: A, 2: C}
POINTS = ('created', 'written', 'file-synced', 'before-rename', 'after-rename', 'after-sync')
COMMIT_POINTS = ('after-rename', 'after-sync')

rows = []
def ok(name): rows.append((name, 'PASS'))
def mutate(b, i): return b[:i] + bytes([b[i] ^ 1]) + b[i + 1:]

def sealed(key, seals=15):
    fd = os.memfd_create('r29a-old-key', os.MFD_ALLOW_SEALING)
    os.write(fd, key)
    if seals:
        fcntl.fcntl(fd, getattr(fcntl, 'F_ADD_SEALS', 1033), seals)
    return fd

def call(p, cmd, data=b'', want=None, exe=TRANS, pre=None, args=(), extra=()):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    fds = (fd, *extra)
    try:
        assert fd == 3, fd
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
        os.close(fd)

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
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    k = sealed(key)
    try:
        assert (fd, k) == (3, 4), (fd, k)
        r = sp.run([str(TRANS), cmd], input=data, capture_output=True,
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
    assert deploy(parent, ROOT / 'r28b/dbes-deploy', 'stage', profile.bundle()[0]).startswith(b'STAGED ')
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

def body_v3(p, gen, current, previous=0, magic=MAGIC, pdev=None, pino=None):
    st = p.stat()
    pdev = st.st_dev if pdev is None else pdev
    pino = st.st_ino if pino is None else pino
    cur = profile_slot(p, current)
    prev = profile_slot(p, previous)
    body = magic + struct.pack('<Q', gen) + cur[:8] + struct.pack('<QQ', pdev, pino) + cur[8:] + prev
    assert len(body) == BODY
    return body

def record(p, gen, current, previous=0, key=None, **kw):
    return sign(body_v3(p, gen, current, previous, **kw), key)

def hmac_record(p, gen, current, previous, key, magic=MAGIC2):
    body = body_v3(p, gen, current, previous, magic=magic)
    return body + hmac.digest(key, body, 'sha256')

def snapshot(p):
    out = {}
    for name in (STATE, PENDING):
        q = p / name
        try:
            st = q.lstat()
        except FileNotFoundError:
            out[name] = None
            continue
        if stat.S_ISREG(st.st_mode):
            out[name] = ('reg', stat.S_IMODE(st.st_mode), st.st_ino, st.st_nlink, st.st_size, q.read_bytes())
        elif stat.S_ISLNK(st.st_mode):
            out[name] = ('lnk', os.readlink(q))
        elif stat.S_ISDIR(st.st_mode):
            out[name] = ('dir', stat.S_IMODE(st.st_mode))
        else:
            out[name] = ('other', stat.S_IFMT(st.st_mode))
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
        _fields_ = [('code', CT.c_ushort), ('jt', CT.c_ubyte), ('jf', CT.c_ubyte), ('k', CT.c_uint32)]
    class SProg(CT.Structure):
        _fields_ = [('len', CT.c_ushort), ('filter', CT.POINTER(SFilter))]
    ins = [(0x20, 0, 0, 4), (0x15, 1, 0, 0xc000003e), (0x06, 0, 0, 0x00050001), (0x20, 0, 0, 0)]
    for n in nums:
        ins += [(0x15, 0, 1, n), (0x06, 0, 0, 0x00050001)]
    ins.append((0x06, 0, 0, 0x7fff0000))
    arr = (SFilter * len(ins))(*(SFilter(*x) for x in ins))
    prog = SProg(len(ins), arr)
    lib = CT.CDLL(None)
    if lib.prctl(38, 1, 0, 0, 0) or lib.prctl(22, 2, CT.byref(prog), 0, 0):
        os._exit(77)

def stopped(p, exe, cmd, data, check_sibling=TRANS):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    assert fd == 3
    try:
        with tempfile.TemporaryFile() as inp:
            inp.write(data)
            inp.seek(0)
            child = sp.Popen([str(exe), cmd], stdin=inp, stdout=sp.PIPE, stderr=sp.PIPE,
                             pass_fds=(3,), env=ENV)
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
                r = sp.run([str(check_sibling), 'status'], pass_fds=(3,),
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
wf=os.open(os.environ['LL_WORK'],os.O_RDONLY|os.O_DIRECTORY);add(wf,handled)
mf=os.open(os.environ['LL_MANAGER'],os.O_RDONLY);add(mf,1<<2)
for path in os.environ['LL_ALLOW'].split(':'):
    af=os.open(path,os.O_RDONLY);add(af,1<<2);os.close(af)
if libc.prctl(38,1,0,0,0): print('nnp',ctypes.get_errno(),file=sys.stderr);sys.exit(92)
if libc.syscall(446,rs,0)<0: print('landlock restrict',ctypes.get_errno(),file=sys.stderr);sys.exit(92)
os.close(rs);os.close(pf);os.close(wf);os.close(mf)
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
    assert fd == 3
    try:
        allow = (getattr(landlock_call, 'allow', None) or
                 '/etc/ld.so.cache:'
                 '/usr/lib/x86_64-linux-gnu/libsodium.so.23.3.0:'
                 '/usr/lib/x86_64-linux-gnu/libc.so.6:'
                 '/usr/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2')
        env = {'PATH': ENV['PATH'], 'LL_PARENT': str(p), 'LL_WORK': str(work),
               'LL_MANAGER': str(TRANS), 'LL_ALLOW': allow}
        r = sp.run(['/usr/bin/python3', '-I', '-S', '-c', WRAP_LL, cmd], input=data,
                   capture_output=True, pass_fds=(3,), env=env, cwd=str(work), timeout=35)
        if want is None:
            assert r.returncode == 1 and r.stdout == b'' and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:200])
        else:
            assert r.returncode == 0 and r.stdout == want and r.stderr == b'', (
                cmd, r.returncode, r.stdout[:80], r.stderr[:200])
        return r
    finally:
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
    path.write_bytes(orig); path.chmod(mode)
    path.chmod(0o600)
    refuses('file-mode')
    path.chmod(mode)
    dpath = root / 'r25g/fixtures'
    dmode = stat.S_IMODE(dpath.stat().st_mode)
    dpath.chmod(0o700)
    refuses('dir-mode')
    dpath.chmod(dmode)
    path.unlink(); path.symlink_to('/dev/null')
    refuses('symlink')
    path.unlink(); path.write_bytes(orig); path.chmod(mode)
    path.unlink()
    refuses('missing')
    path.write_bytes(orig); path.chmod(mode)
    extra = root / 'extra-active-file'
    extra.write_bytes(b'x'); extra.chmod(0o600)
    refuses('extra')
    extra.unlink()
    call(p, 'status', want=tok)
    ok(f'active-tree-{tag}-restored')

def main(dest):
    with tempfile.TemporaryDirectory() as td:
        base = pathlib.Path(td)
        # ---------------------------------------------------------------
        # General public-key authentication, target integrity and transitions.
        p = base / 'parent'
        p.mkdir(mode=0o700)
        publish(p, A)
        publish_rc2(p)
        verify_trees(p, 'published')

        call(p, 'status', want=b'EMPTY\n')
        for cmd in ('core-version', 'core-catalog', 'core-build', 'core-inspect'):
            call(p, cmd, b'', want=None)
        ok('inactive-core-refused')
        call(p, 'rollback', record(p, 1, 0, 0), want=None)
        ok('empty-rollback-refused')
        p.chmod(0o755)
        call(p, 'status', want=None)
        p.chmod(0o700)
        ok('private-parent-mode')
        call(p, 'not-a-command', want=None)
        call(p, 'status', args=('extra',), want=None)
        ok('command-arity')

        # Request byte mutations: all 208 bytes of a valid v3 signed record.
        base_tok = record(p, 1, 1, 0)
        for i in range(N):
            before = snapshot(p)
            call(p, 'activate', mutate(base_tok, i), want=None)
            assert snapshot(p) == before
        ok('v3-request-byte-mutations')
        for label, data in (
            ('empty', b''), ('short', base_tok[:-1]), ('long', base_tok + b'x'),
            ('double', base_tok * 2),
        ):
            call(p, 'activate', data, want=None)
            ok('framing-' + label)
        wrong_signer = signer(b'Project Zero R29-A WRONG LAB TEST ONLY')
        wrong_tok = sign(base_tok[:BODY], wrong_signer)
        call(p, 'activate', wrong_tok, want=None)
        ok('wrong-authority-activation')
        forged_body = bytearray(base_tok[:BODY]); forged_body[8] ^= 1
        call(p, 'activate', bytes(forged_body) + base_tok[BODY:], want=None)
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
        call_with_extra_key(p, old_key, 'activate', wrong_tok, want=None)
        ok('extra-hmac-fd-no-authority')

        # Correctly signed but semantically malformed v3 records.
        bad_slots = []
        s1 = profile_slot(p, 1)
        s2 = profile_slot(p, 2)
        d1, i1 = struct.unpack('<QQ', s1[8:24])
        d2, i2 = struct.unpack('<QQ', s2[8:24])
        h1, h2 = s1[24:], s2[24:]
        zero = bytes(32)
        inact = bytes(56)
        def rawslot(ident, dev, ino, digest): return struct.pack('<QQQ', ident, dev, ino) + digest
        def rawbody(gen, cur, prev, magic=MAGIC, pdev=None, pino=None):
            st = p.stat()
            body = magic + struct.pack('<Q', gen) + cur[:8] + struct.pack(
                '<QQ', st.st_dev if pdev is None else pdev,
                st.st_ino if pino is None else pino) + cur[8:] + prev
            assert len(body) == BODY, len(body)
            return body
        bad_slots += [
            ('magic', rawbody(1, rawslot(1, d1, i1, h1), inact, magic=MAGIC2)),
            ('magic-legacy', rawbody(1, rawslot(1, d1, i1, h1), inact, magic=MAGIC1)),
            ('gen-zero', rawbody(0, rawslot(1, d1, i1, h1), inact)),
            ('gen-minus', rawbody((1 << 64) - 1, rawslot(1, d1, i1, h1), inact)),
            ('gen-sign', rawbody(1 << 63, rawslot(1, d1, i1, h1), inact)),
            ('parent-dev', rawbody(1, rawslot(1, d1, i1, h1), inact, pdev=p.stat().st_dev + 1)),
            ('parent-ino', rawbody(1, rawslot(1, d1, i1, h1), inact, pino=p.stat().st_ino + 1)),
            ('current-zero-id', rawbody(1, rawslot(0, d1, i1, h1), inact)),
            ('current-id-three', rawbody(1, rawslot(3, d1, i1, h1), inact)),
            ('current-id1-pin2', rawbody(1, rawslot(1, d2, i2, h2), inact)),
            ('current-id2-pin1', rawbody(1, rawslot(2, d1, i1, h1), inact)),
            ('current-bad-dev', rawbody(1, rawslot(1, d1 + 1, i1, h1), inact)),
            ('current-bad-ino', rawbody(1, rawslot(1, d1, i1 + 1, h1), inact)),
            ('current-zero-hash', rawbody(1, rawslot(1, d1, i1, zero), inact)),
            ('current-pin2-hash', rawbody(1, rawslot(1, d1, i1, h2), inact)),
            ('inactive-dev', rawbody(1, rawslot(1, d1, i1, h1), rawslot(0, 1, 0, zero))),
            ('inactive-ino', rawbody(1, rawslot(1, d1, i1, h1), rawslot(0, 0, 1, zero))),
            ('inactive-hash', rawbody(1, rawslot(1, d1, i1, h1), rawslot(0, 0, 0, h1))),
            ('inactive-id', rawbody(1, rawslot(1, d1, i1, h1), rawslot(3, 0, 0, zero))),
            ('previous-rc1-on-activate', rawbody(1, rawslot(1, d1, i1, h1), rawslot(1, d1, i1, h1))),
            ('previous-pin2', rawbody(1, rawslot(1, d1, i1, h1), rawslot(1, d2, i2, h2))),
            ('previous-id2', rawbody(1, rawslot(1, d1, i1, h1), rawslot(2, d2, i2, h2))),
            ('previous-dev', rawbody(1, rawslot(1, d1, i1, h1), rawslot(1, d1 + 1, i1, h1))),
            ('previous-ino', rawbody(1, rawslot(1, d1, i1, h1), rawslot(1, d1, i1 + 1, h1))),
            ('previous-hash', rawbody(1, rawslot(1, d1, i1, h1), rawslot(1, d1, i1, h2))),
        ]
        for label, body in bad_slots:
            assert len(body) == BODY, (label, len(body))
            before = snapshot(p)
            call(p, 'activate', sign(body), want=None)
            assert snapshot(p) == before
            ok('signed-invalid-' + label)

        # Unsafe pending residue is never removed; authenticated valid residue is.
        for label, maker in (
            ('symlink', lambda q: q.symlink_to('/dev/null')),
            ('directory', lambda q: q.mkdir(mode=0o700)),
            ('mode', lambda q: (q.write_bytes(b'x'), q.chmod(0o644))),
            ('oversize', lambda q: (q.write_bytes(bytes(N + 1)), q.chmod(0o600))),
            ('hardlink', lambda q: (q.write_bytes(b'x'), q.chmod(0o600), os.link(q, q.parent / 'plink'))),
        ):
            q = p / PENDING
            remove_path(q)
            maker(q)
            before = snapshot(p)
            call(p, 'activate', base_tok, want=None)
            assert snapshot(p) == before
            ok('unsafe-pending-' + label)
            if label == 'hardlink':
                remove_path(p / 'plink')
            remove_path(q)
        write_pending(p, b'valid-residue')
        before = snapshot(p)
        call(p, 'activate', wrong_tok, want=None)
        assert snapshot(p) == before
        ok('auth-before-pending-cleanup')
        call_with_extra_key(p, old_key, 'activate', base_tok, want=base_tok)
        assert (p / STATE).read_bytes() == base_tok and not (p / PENDING).exists()
        assert stat.S_IMODE((p / STATE).stat().st_mode) == 0o600
        ok('valid-pending-cleaned')
        g = 1
        state_tok = base_tok

        def bstate():
            assert (p / STATE).read_bytes() == state_tok
            st = (p / STATE).stat()
            assert stat.S_IMODE(st.st_mode) == 0o600 and st.st_nlink == 1

        # Active RC1: core admission, state integrity, metadata refusals.
        bstate()
        call(p, 'status', want=state_tok)
        ok('signed-state-status')
        core_checks(p, 1)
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
        q.chmod(0o644); call(p, 'status', want=None); q.chmod(0o600)
        ok('state-mode')
        hl = p / 'state-hardlink'; os.link(q, hl); call(p, 'status', want=None); hl.unlink()
        ok('state-hardlink')
        bak = p / 'state-backup'; q.rename(bak); q.symlink_to(bak)
        call(p, 'status', want=None); q.unlink(); bak.rename(q)
        ok('state-symlink')
        for label, data in (('short', state_tok[:N - 1]), ('long', state_tok + b'x'), ('zero', b'')):
            q.write_bytes(data); q.chmod(0o600)
            call(p, 'status', want=None)
            q.write_bytes(state_tok); q.chmod(0o600)
            ok('state-size-' + label)
        q.unlink(); q.mkdir(mode=0o600)
        call(p, 'status', want=None); q.rmdir(); q.write_bytes(state_tok); q.chmod(0o600)
        ok('state-directory')
        q.write_bytes(record(p, g, 1, 0, key=wrong_signer)); q.chmod(0o600)
        call(p, 'status', want=None)
        q.write_bytes(state_tok); q.chmod(0o600)
        ok('state-wrong-authority')
        for i in range(N):
            bad = mutate(state_tok, i)
            q.write_bytes(bad); q.chmod(0o600)
            call(p, 'status', want=None)
            assert q.read_bytes() == bad
        q.write_bytes(state_tok); q.chmod(0o600)
        ok('state-byte-mutations')
        q.write_bytes(mutate(state_tok, 20)); q.chmod(0o600)
        before = snapshot(p)
        call(p, 'rollback', record(p, 2, 0, 0), want=None)
        assert snapshot(p) == before
        q.write_bytes(state_tok); q.chmod(0o600)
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
            ('activate-form', record(p, g + 1, 2, 0)[:BODY]),
            ('current-one', record(p, g + 1, 1, 1)[:BODY]),
            ('previous-zero', record(p, g + 1, 2, 0)[:BODY]),
            ('previous-dev', ub[:96] + struct.pack('<Q', struct.unpack('<Q', ub[96:104])[0] + 1) + ub[104:]),
            ('previous-ino', ub[:104] + struct.pack('<Q', struct.unpack('<Q', ub[104:112])[0] + 1) + ub[112:]),
            ('previous-hash', ub[:112] + bytes.fromhex(C.CHASH)),
            ('current-hash', ub[:56] + bytes.fromhex(A.CHASH) + ub[88:]),
            ('parent-dev', ub[:24] + struct.pack('<Q', p.stat().st_dev + 1) + ub[32:]),
        ]
        for label, body in upbad:
            before = snapshot(p)
            call(p, 'upgrade', sign(body), want=None)
            assert snapshot(p) == before
            ok('upgrade-signed-invalid-' + label)
        call(p, 'rollback', upgrade, want=None)
        ok('rollback-rejects-upgrade-token')
        # Corrupt active RC1 or successor RC2 blocks upgrade.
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

        # Successful upgrade, RC2 inspection, legacy manager fails closed.
        call(p, 'upgrade', upgrade, want=upgrade)
        g += 1
        state_tok = upgrade
        bstate()
        ok('actual-rc1-to-rc2-upgrade')
        call(p, 'status', want=upgrade)
        core_checks(p, 2)
        landlock_checks(p, 2, base / 'llwork-rc2', 'rc2')
        active_tree_faults(p, 2, 'rc2')
        before = snapshot(p)
        old_key = os.urandom(32)
        for cmd, data in (('status', b''), ('core-version', b''),
                          ('activate', record(p, g + 1, 1, 0)),
                          ('rollback', record(p, g + 1, 0, 0))):
            old_call(p, cmd, old_key, data, want=None, exe=OLD_E)
        assert snapshot(p) == before
        old_call(p, 'status', old_key, want=None, exe=OLD_C)
        old_call(p, 'core-version', old_key, want=None, exe=OLD_C)
        assert snapshot(p) == before
        ok('old-managers-fail-closed-on-v3-state')
        call(p, 'upgrade', upgrade, want=None)
        ok('stale-upgrade-token-refused')

        # Malformed rollback requests, then corrupt-current rollback.
        rollback = record(p, g + 1, 1, 0)
        rb = rollback[:BODY]
        rbad = [
            ('previous-nonzero', record(p, g + 1, 1, 1)[:BODY]),
            ('current-two', record(p, g + 1, 2, 0)[:BODY]),
            ('deactivate-prev-nonzero', record(p, g + 1, 0, 1)[:BODY]),
            ('deactivate-nonzero-hash',
             record(p, g + 1, 0, 0)[:56] + bytes.fromhex(A.CHASH) + record(p, g + 1, 0, 0)[88:BODY]),
            ('wrong-dev', rb[:40] + struct.pack('<Q', struct.unpack('<Q', rb[40:48])[0] + 1) + rb[48:]),
            ('wrong-ino', rb[:48] + struct.pack('<Q', struct.unpack('<Q', rb[48:56])[0] + 1) + rb[56:]),
            ('wrong-hash', rb[:56] + bytes.fromhex(C.CHASH) + rb[88:]),
            ('same-gen', record(p, g, 1, 0)[:BODY]),
        ]
        for label, body in rbad:
            before = snapshot(p)
            call(p, 'rollback', sign(body), want=None)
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
        g += 1; state_tok = upgrade2; bstate()
        f = p / A.DEST / 'r25g/pz-core'; original = f.read_bytes()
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
        g += 1; state_tok = retry_rb; bstate()
        ok('restored-previous-rollback')
        core_checks(p, 1, prefix='after-previous-rollback')

        # Deactivation succeeds even with corrupt current target.
        f = p / A.DEST / 'r25g/pz-core'; original = f.read_bytes()
        f.write_bytes(mutate(original, 0))
        deact = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact, want=deact)
        g += 1; state_tok = deact; bstate()
        f.write_bytes(original)
        call(p, 'status', want=deact)
        call(p, 'core-version', want=None)
        ok('deactivate-corrupt-current')

        # Direct RC2 fresh activation; rollback with missing current dir.
        direct = record(p, g + 1, 2, 0)
        call(p, 'activate', direct, want=direct)
        g += 1; state_tok = direct; bstate()
        core_checks(p, 2, prefix='direct-rc2-core')
        moved = base / 'moved-rc2'
        shutil.move(str(p / C.DEST), str(moved))
        call(p, 'status', want=None)
        call(p, 'core-version', want=None)
        deact2 = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact2, want=deact2)
        g += 1; state_tok = deact2; bstate()
        shutil.move(str(moved), str(p / C.DEST))
        call(p, 'status', want=deact2)
        ok('rollback-missing-current-deactivates')
        verify_trees(p, 'general-after-chains')

        # Exhaustive restored-previous tree mutation matrix for rollback.
        act = record(p, g + 1, 1, 0)
        call(p, 'activate', act, want=act); g += 1; state_tok = act
        up = record(p, g + 1, 2, 1)
        call(p, 'upgrade', up, want=up); g += 1; state_tok = up
        rb = record(p, g + 1, 1, 0)
        f1, d1, _ = V1.check_archive(A.bundle()[0], A.CHASH)
        for rel, (data, mode) in sorted(f1.items()):
            path = p / A.DEST / rel
            write = bytearray(data); write[0] ^= 1
            path.write_bytes(write); path.chmod(mode)
            before = snapshot(p)
            call(p, 'rollback', rb, want=None)
            assert snapshot(p) == before
            path.write_bytes(data); path.chmod(mode)
        ok('rollback-target-file-mutations')
        expected_dirs1 = {pathlib.PurePosixPath(x).relative_to(V1.NAME).as_posix(): mode
                          for x, mode in d1.items()}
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
        extra.write_bytes(b'x'); extra.chmod(0o644)
        before = snapshot(p); call(p, 'rollback', rb, want=None); assert snapshot(p) == before
        extra.unlink()
        victim = p / A.DEST / 'r25g/fixtures/forward.pzir'
        saved = victim.read_bytes(); victim.unlink()
        before = snapshot(p); call(p, 'rollback', rb, want=None); assert snapshot(p) == before
        victim.write_bytes(saved); victim.chmod(0o644)
        victim.unlink(); victim.symlink_to('/dev/null')
        before = snapshot(p); call(p, 'rollback', rb, want=None); assert snapshot(p) == before
        victim.unlink(); victim.write_bytes(saved); victim.chmod(0o644)
        ok('rollback-target-special-entries')
        call(p, 'rollback', rb, want=rb)
        g += 1; state_tok = rb; bstate()
        deact3 = record(p, g + 1, 0, 0)
        call(p, 'rollback', deact3, want=deact3)
        g += 1; state_tok = deact3
        f = p / A.DEST / 'r25g/pz-core'
        original = f.read_bytes()
        f.write_bytes(mutate(original, 0))
        before = snapshot(p)
        call(p, 'activate', record(p, g + 1, 1, 0), want=None)
        assert snapshot(p) == before
        f.write_bytes(original); f.chmod(0o755)
        ok('activate-rejects-corrupt-target')
        verify_trees(p, 'general-final')

        # ---------------------------------------------------------------
        # Version-domain separation: old HMAC states/requests fail closed in
        # v3; old managers fail closed on v3; signed old-magic records reject.
        pl = base / 'legacy'
        pl.mkdir(mode=0o700)
        publish(pl, A)
        publish_rc2(pl)
        old_key = os.urandom(32)
        st = pl.stat()
        target = (pl / A.DEST).stat()
        legacy1_body = struct.pack(
            '<8s6Q', MAGIC1, 1, 1, st.st_dev, st.st_ino,
            target.st_dev, target.st_ino) + bytes.fromhex(A.CHASH)
        assert len(legacy1_body) == 88
        legacy1 = legacy1_body + hmac.digest(old_key, legacy1_body, 'sha256')
        assert len(legacy1) == 120
        old_call(pl, 'activate', old_key, legacy1, want=legacy1, exe=OLD_C)
        assert (pl / STATE).read_bytes() == legacy1
        before = snapshot(pl)
        call(pl, 'status', want=None)
        call(pl, 'core-version', want=None)
        assert snapshot(pl) == before
        ok('v3-rejects-legacy-120-state')

        v2 = hmac_record(pl, 1, 1, 0, old_key, magic=MAGIC2)
        assert len(v2) == 176
        write_state(pl, v2)
        old_call(pl, 'status', old_key, want=v2, exe=OLD_E)
        before = snapshot(pl)
        call(pl, 'status', want=None)
        call(pl, 'core-version', want=None)
        call(pl, 'activate', legacy1, want=None)
        call(pl, 'activate', v2, want=None)
        assert snapshot(pl) == before
        ok('v3-rejects-legacy-176-state-and-old-requests')

        for label, magic in (('v1', MAGIC1), ('v2', MAGIC2)):
            forged = record(pl, 1, 1, 0, magic=magic)
            write_state(pl, forged)
            before = snapshot(pl)
            call(pl, 'status', want=None)
            call(pl, 'core-version', want=None)
            assert snapshot(pl) == before
            ok('v3-rejects-signed-old-magic-state-' + label)

        remove_path(pl / STATE)
        valid = record(pl, 1, 1, 0)
        call(pl, 'activate', valid, want=valid)
        old_call(pl, 'status', old_key, want=None, exe=OLD_E)
        old_call(pl, 'status', old_key, want=None, exe=OLD_C)
        assert (pl / STATE).read_bytes() == valid
        ok('old-managers-fail-closed-on-v3-state')
        verify_trees(pl, 'legacy-domain-final')

        # ---------------------------------------------------------------
        # Actual interruptions, failed fsync, syscall refusal and recovery.
        pp = base / 'faults'
        pp.mkdir(mode=0o700)
        publish(pp, A)
        publish_rc2(pp)
        probes = {}
        probedir = base / 'probes'
        probedir.mkdir(mode=0o700)
        for name in POINTS + ('fail-file-sync', 'fail-parent-sync'):
            path = probedir / ('dbes-transition-' + name)
            path.write_bytes(probe_layout(name))
            path.chmod(0o755)
            probes[name] = path
        g = 0
        init = record(pp, 1, 1, 0)
        call(pp, 'activate', init, want=init)
        g = 1
        base_tok = record(pp, 2, 0, 0)
        call(pp, 'rollback', base_tok, want=base_tok)
        g = 2
        old_state = snapshot(pp)

        for point in POINTS:
            # activate RC1
            tok = record(pp, g + 1, 1, 0)
            stopped(pp, probes[point], 'activate', tok)
            ok('SIGKILL-activate-' + point)
            ok('LOCK-contended-activate-' + point)
            if point in COMMIT_POINTS:
                assert (pp / STATE).read_bytes() == tok and not (pp / PENDING).exists()
                call(pp, 'activate', tok, want=None)
            else:
                assert (pp / STATE).read_bytes() == snapshot_state(old_state)
                assert (pp / PENDING).exists()
                call(pp, 'activate', tok, want=tok)
                assert not (pp / PENDING).exists()
            g += 1
            base_tok = tok
            # upgrade RC1 -> RC2
            tok2 = record(pp, g + 1, 2, 1)
            stopped(pp, probes[point], 'upgrade', tok2)
            ok('SIGKILL-upgrade-' + point)
            ok('LOCK-contended-upgrade-' + point)
            if point in COMMIT_POINTS:
                assert (pp / STATE).read_bytes() == tok2 and not (pp / PENDING).exists()
                call(pp, 'upgrade', tok2, want=None)
            else:
                assert (pp / STATE).read_bytes() == base_tok
                assert (pp / PENDING).exists()
                call(pp, 'upgrade', tok2, want=tok2)
                assert not (pp / PENDING).exists()
            g += 1
            # rollback RC2 -> RC1
            tok3 = record(pp, g + 1, 1, 0)
            stopped(pp, probes[point], 'rollback', tok3)
            ok('SIGKILL-rollback-' + point)
            ok('LOCK-contended-rollback-' + point)
            if point in COMMIT_POINTS:
                assert (pp / STATE).read_bytes() == tok3
                call(pp, 'rollback', tok3, want=None)
            else:
                assert (pp / STATE).read_bytes() == tok2
                assert (pp / PENDING).exists()
                call(pp, 'rollback', tok3, want=tok3)
                assert not (pp / PENDING).exists()
            g += 1
            # deactivate RC1
            tok4 = record(pp, g + 1, 0, 0)
            call(pp, 'rollback', tok4, want=tok4)
            g += 1
            base_tok = tok4
            old_state = snapshot(pp)
            assert (pp / STATE).read_bytes() == tok4 and not (pp / PENDING).exists()

        # Failed file fsync leaves old state + bounded pending residue; retry works.
        probe_fs = probes['fail-file-sync']
        tok = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok
        ok('fail-file-sync-activate')
        call(pp, 'activate', tok, want=tok); g += 1; base_tok = tok
        tok2 = record(pp, g + 1, 2, 1)
        call(pp, 'upgrade', tok2, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok2
        ok('fail-file-sync-upgrade')
        call(pp, 'upgrade', tok2, want=tok2); g += 1; base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        call(pp, 'rollback', tok3, exe=probe_fs, want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok3
        ok('fail-file-sync-rollback')
        call(pp, 'rollback', tok3, want=tok3); g += 1; base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok4, want=tok4); g += 1; base_tok = tok4
        assert not (pp / PENDING).exists()

        # Failed parent fsync: rename committed, command reports failure, retry stale.
        probe_ps = probes['fail-parent-sync']
        tok = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok and not (pp / PENDING).exists()
        call(pp, 'activate', tok, want=None)
        call(pp, 'status', want=tok)
        ok('fail-parent-sync-activate')
        g += 1; base_tok = tok
        tok2 = record(pp, g + 1, 2, 1)
        call(pp, 'upgrade', tok2, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok2
        call(pp, 'upgrade', tok2, want=None)
        ok('fail-parent-sync-upgrade')
        g += 1; base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        call(pp, 'rollback', tok3, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok3
        call(pp, 'rollback', tok3, want=None)
        ok('fail-parent-sync-rollback')
        g += 1; base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok4, exe=probe_ps, want=None)
        assert (pp / STATE).read_bytes() == tok4
        call(pp, 'rollback', tok4, want=None)
        ok('fail-parent-sync-deactivate')
        g += 1; base_tok = tok4

        # Rename denied after valid pending write, then retried.
        tok = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok
        ok('rename-denied-activate')
        call(pp, 'activate', tok, want=tok); g += 1; base_tok = tok
        tok2 = record(pp, g + 1, 2, 1)
        call(pp, 'upgrade', tok2, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok2
        ok('rename-denied-upgrade')
        call(pp, 'upgrade', tok2, want=tok2); g += 1; base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        call(pp, 'rollback', tok3, pre=lambda: deny(316), want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok3
        ok('rename-denied-rollback')
        call(pp, 'rollback', tok3, want=tok3); g += 1; base_tok = tok3

        # Read-only status avoids mutation syscalls while active.
        call(pp, 'status', pre=lambda: deny(316, 263, 74), want=base_tok)
        ok('status-readonly-syscalls')
        # Pending cleanup refusal leaves residue untouched.
        deact = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', deact, want=deact); g += 1; base_tok = deact
        write_pending(pp, b'residue')
        tok = record(pp, g + 1, 1, 0)
        call(pp, 'activate', tok, pre=lambda: deny(263), want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == b'residue'
        ok('unlink-denied-pending-cleanup')
        call(pp, 'activate', tok, want=tok); g += 1; base_tok = tok
        # fsync denied during transition.
        tok2 = record(pp, g + 1, 2, 1)
        call(pp, 'upgrade', tok2, pre=lambda: deny(74), want=None)
        assert (pp / STATE).read_bytes() == base_tok and (pp / PENDING).read_bytes() == tok2
        ok('fsync-denied-transition')
        call(pp, 'upgrade', tok2, want=tok2); g += 1; base_tok = tok2
        tok3 = record(pp, g + 1, 1, 0)
        call(pp, 'rollback', tok3, want=tok3); g += 1; base_tok = tok3
        tok4 = record(pp, g + 1, 0, 0)
        call(pp, 'rollback', tok4, want=tok4); g += 1; base_tok = tok4
        assert not (pp / PENDING).exists()
        verify_trees(pp, 'faults-final')

    with pathlib.Path(dest).open('w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['case', 'result'])
        w.writerows(rows)
    print(len(rows), 'signed RC2 failure/recovery acceptance checks passed')

def snapshot_state(snap):
    v = snap[STATE]
    assert v is not None and v[0] == 'reg'
    return v[5]

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else R / 'run/recovery-cases.csv')
