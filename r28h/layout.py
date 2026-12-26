"""Literal native anchored root-signed keyring transition manager; layout only.

The executable instructions are literal x86-64 bytes. Python only packs ELF
metadata, relative fixups, the pinned public laboratory root test key and
literal data tables. Ed25519 verification uses the installed libsodium.
"""
import hashlib, importlib.util, pathlib, struct, sys

R = pathlib.Path(__file__).resolve().parent
ROOT = R.parent


def load(path, name):
    s = importlib.util.spec_from_file_location(name, ROOT / path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


P = load('r28h/profiles.py', '_r28h_profiles')
A, C = P.A, P.C
KH = load('r24a/byte_layout.py', '_r28h_packer')
I, imm = KH.Image, KH.imm

MAGIC = b'PZDBAC07'
KR_MAGIC = b'PZDBKR04'
AN_MAGIC = b'PZDBAN03'
STATE = '.pz-dbes-active-11-v1'
PENDING = '.pz-dbes-active-pending-11-v1'
KEYRING = '.pz-dbes-keyring-11-v1'
KPENDING = '.pz-dbes-keyring-pending-11-v1'
ANCHOR = '.pz-dbes-anchor-11-v1'
APENDING = '.pz-dbes-anchor-pending-11-v1'
N = 216
BODY = 152
SIG = 64
KR_N = 304
KR_BODY = 240
KR_SIG = 64
KR_SLOT = 48
KR_SLOT_BASE = 48
KR_SLOTS = 4
AN_N = 192
AN_BODY = 128
AN_SIG = 64
# PUBLIC LAB ROOT TEST KEY ONLY. No private key or production credential here.
ROOTPUB = bytes.fromhex('2628d9c7df540cc05231aa0001c1fa8b0d71a2c0340791d6d4d7b9f4d9d93e34')
GOT_INIT = 0
GOT_VERIFY = 1

STATE_MARKS = ('created', 'written', 'file-synced', 'before-rename',
               'after-rename', 'after-sync')
KR_MARKS = ('keyring-created', 'keyring-written', 'keyring-file-synced',
            'keyring-before-rename', 'keyring-after-rename', 'keyring-after-sync')
AN_MARKS = ('anchor-created', 'anchor-written', 'anchor-file-synced',
            'anchor-before-rename', 'anchor-after-rename', 'anchor-after-sync')
SA_MARKS = ('state-anchor-created', 'state-anchor-written',
            'state-anchor-file-synced', 'state-anchor-before-rename',
            'state-anchor-after-rename', 'state-anchor-after-sync')
FAILS = ('fail-file-sync', 'fail-parent-sync',
         'fail-keyring-file-sync', 'fail-keyring-parent-sync',
         'fail-anchor-file-sync', 'fail-anchor-parent-sync',
         'fail-state-anchor-file-sync', 'fail-state-anchor-parent-sync')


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


def layout(probe=None):
    allowed = {None, *STATE_MARKS, *KR_MARKS, *AN_MARKS, *SA_MARKS, *FAILS}
    assert probe in allowed, probe
    profiles = {1: A.bundle()[2:], 2: C.bundle()[2:]}
    dm = {1: A.modes(), 2: C.modes()}
    a = I()
    h, L, j = a.h, a.label, a.rel
    ext_fix = []

    def extcall(slot):
        h('ff15')
        ext_fix.append((len(a.b), slot))
        h('00000000')

    z = lambda s: j('0f84', s)
    nz = lambda s: j('0f85', s)
    go = lambda s: j('e9', s)
    call = lambda s: j('e8', s)

    def sysc(n):
        h('b8' + imm(n) + ' 0f05')

    def zero(label='bad'):
        h('4885c0'); nz(label)

    def neg(label='bad'):
        h('4885c0'); j('0f88', label)

    (UID, PARENT, MODE, DFD, FD, COUNT, SIZE, FMODE, READLEN, EXISTS,
     OUTFD, REC, OLDSIZE, TVER, KEXISTS, KEYSLOT,
     ANFD, ANEXISTS, ANPEND, TMP) = range(0, 80, 4)
    (ST, PRE, ROOTST, PARENTST, STATEST, KST, ANST, ASTAT, APST) = (
        144, 288, 432, 576, 720, 864, 1008, 1152, 1296)
    SDIGEST = 80
    DIRFDS, DIGEST, MASK = 1440, 1696, 1728
    OLD, NEW = 1792, 2016
    SRAN = NEW + N
    KR = 2448
    KRNEW = 2768
    KREQ_AN = KRNEW + KR_N
    AN = 3296
    ANP = 3504
    ARGV, ENV, DENTS, BUF = 3712, 3744, 3760, 12288
    assert all(DIRFDS+4*len(dirs)<=DIGEST and BUF+max(x[1] for x in files.values())<0x80000 for dirs,files in profiles.values())

    def put(o):
        h('41898424' + imm(o))

    def get(o):
        h('418b8424' + imm(o))

    def getq(o):
        h('498b8424' + imm(o))

    def edi(o):
        h('418bbc24' + imm(o))

    def rsi(o):
        h('498db424' + imm(o))

    def rdi(o):
        h('498dbc24' + imm(o))

    def setv(o, n):
        h('41c78424' + imm(o) + imm(n))

    def cmpv(o, n):
        h('4181bc24' + imm(o) + imm(n))

    def incv(o):
        h('418b8424' + imm(o) + ' 83c001 41898424' + imm(o))

    def own(off, label='bad'):
        get(UID); h('413b8424' + imm(off + 28)); nz(label)

    def stat(fd, off=ST, label='bad'):
        edi(fd); rsi(off); sysc(5); zero(label)

    def dircheck(fd, off=ST, label='bad', mode=0o700):
        stat(fd, off, label); own(off, label); cmpv(off + 24, 0o40000 | mode); nz(label)

    def opendir(fd, label, out, err='bad', mode=0o700):
        edi(fd); j('488d35', label); h('ba00000b00 4531d2'); sysc(257); neg(err)
        put(out); dircheck(out, label=err, mode=mode)

    def lookup_at(fdvar, label, off):
        edi(fdvar); j('488d35', label); h('498d9424' + imm(off) + ' 41ba00010000'); sysc(262)

    def lookup(label, off):
        lookup_at(PARENT, label, off)

    def lookup_anchor(label, off):
        lookup_at(ANFD, label, off)

    def same(x, y, offsets=(0, 8, 16, 24, 48)):
        for o in offsets:
            getq(x + o); h('493b8424' + imm(y + o)); nz('bad')

    def regular(off, mode, size=None):
        own(off); cmpv(off + 24, 0o100000 | mode); nz('bad')
        h('4983bc24' + imm(off + 16) + '01'); nz('bad')
        if size is not None:
            getq(off + 48); h('483d' + imm(size)); nz('bad')

    def mark(name):
        if probe == name:
            sysc(39); h('89c7 be13000000'); sysc(62); zero()

    def close(fd):
        edi(fd); sysc(3); zero()

    def sync(fd):
        edi(fd); sysc(74); zero()

    def ack(off, n):
        rsi(off); h('ba' + imm(n) + ' bf01000000'); go('emit')

    def read_input(buf, n, tag):
        setv(READLEN, 0)
        L(tag + '.read')
        get(READLEN)
        h('498db404' + imm(buf) + ' ba' + imm(n + 1) + ' 29c2 31ff 31c0 0f05 4883f8fc')
        z(tag + '.read')
        h('4885c0'); j('0f88', 'bad'); z(tag + '.end')
        h('41018424' + imm(READLEN))
        cmpv(READLEN, n); j('0f87', 'bad')
        go(tag + '.read')
        L(tag + '.end')
        cmpv(READLEN, n); nz('bad')

    def commit_state_anchor(req_st_off, req_an_off, exists_off,
                            saved_st_off, saved_an_off, prefix):
        # Clean stale pending state and finalize/clean pending anchor only
        # after the composite state+anchor request has been authenticated.
        L(prefix + '.sp.check')
        lookup('pending', PRE)
        h('4883f8fe'); z(prefix + '.sp.done'); zero()
        regular(PRE, 0o600)
        getq(PRE + 48); h('483d' + imm(N)); j('0f87', 'bad')
        edi(PARENT); j('488d35', 'pending'); h('31d2'); sysc(263)
        zero(); sync(PARENT)
        L(prefix + '.sp.done')

        lookup_anchor('anchor-pending', APST)
        h('4883f8fe'); z(prefix + '.ap.done'); zero()
        regular(APST, 0o600)
        getq(APST + 48); h('483d' + imm(AN_N)); j('0f87', 'bad')
        cmpv(ANPEND, 0); z(prefix + '.ap.clean')
        edi(ANFD); j('488d35', 'anchor-pending'); get(ANFD); h('89c2')
        j('4c8d15', 'anchor'); h('4531c0')
        cmpv(ANEXISTS, 0); nz(prefix + '.ap.fin.commit'); h('41b801000000')
        L(prefix + '.ap.fin.commit'); sysc(316); zero(); sync(ANFD)
        lookup_anchor('anchor', ASTAT); zero()
        setv(ANEXISTS, 1); setv(ANPEND, 0)
        go(prefix + '.ap.done')
        L(prefix + '.ap.clean')
        edi(ANFD); j('488d35', 'anchor-pending'); h('31d2'); sysc(263)
        zero(); sync(ANFD)
        L(prefix + '.ap.done')

        # Stage synced state pending record in the managed parent.
        lookup('pending', PRE); h('4883f8fe'); nz('bad')
        edi(PARENT); j('488d35', 'pending')
        h('bac1000a00 41ba80010000'); sysc(257); neg()
        put(OUTFD); mark(STATE_MARKS[0])
        rsi(req_st_off); h('ba' + imm(N)); edi(OUTFD); call('write')
        mark(STATE_MARKS[1])
        if probe == 'fail-file-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(OUTFD)
        mark(STATE_MARKS[2]); stat(OUTFD, PRE); regular(PRE, 0o600, N)
        close(OUTFD)
        lookup('pending', ST); zero(); same(PRE, ST)

        # Stage synced anchor pending record in the external anchor directory.
        lookup_anchor('anchor-pending', APST); h('4883f8fe'); nz('bad')
        edi(ANFD); j('488d35', 'anchor-pending')
        h('bac1000a00 41ba80010000'); sysc(257); neg()
        put(OUTFD); mark(SA_MARKS[0])
        rsi(req_an_off); h('ba' + imm(AN_N)); edi(OUTFD); call('write')
        mark(SA_MARKS[1])
        if probe == 'fail-state-anchor-file-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(OUTFD)
        mark(SA_MARKS[2]); stat(OUTFD, APST); regular(APST, 0o600, AN_N)
        close(OUTFD)
        lookup_anchor('anchor-pending', ST); zero(); same(APST, ST)
        # Persist both pending names before committing the first record.
        sync(ANFD); sync(PARENT)

        # Commit state atomically, then commit anchor atomically.
        lookup('state', ST); cmpv(exists_off, 0); nz(prefix + '.st.present')
        h('4883f8fe'); nz('bad'); go(prefix + '.st.rename')
        L(prefix + '.st.present'); zero(); same(saved_st_off, ST)
        L(prefix + '.st.rename'); mark(STATE_MARKS[3])
        edi(PARENT); j('488d35', 'pending'); get(PARENT); h('89c2')
        j('4c8d15', 'state'); h('4531c0')
        cmpv(exists_off, 0); nz(prefix + '.st.commit'); h('41b801000000')
        L(prefix + '.st.commit'); sysc(316); zero()
        mark(STATE_MARKS[4]); lookup('state', ST); zero(); same(PRE, ST)
        if probe == 'fail-parent-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(PARENT)
        mark(STATE_MARKS[5])

        lookup_anchor('anchor', ST); cmpv(ANEXISTS, 0); nz(prefix + '.an.present')
        h('4883f8fe'); nz('bad'); go(prefix + '.an.rename')
        L(prefix + '.an.present'); zero(); same(saved_an_off, ST)
        L(prefix + '.an.rename'); mark(SA_MARKS[3])
        edi(ANFD); j('488d35', 'anchor-pending'); get(ANFD); h('89c2')
        j('4c8d15', 'anchor'); h('4531c0')
        cmpv(ANEXISTS, 0); nz(prefix + '.an.commit'); h('41b801000000')
        L(prefix + '.an.commit'); sysc(316); zero()
        mark(SA_MARKS[4]); lookup_anchor('anchor', ST); zero(); same(APST, ST)
        if probe == 'fail-state-anchor-parent-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(ANFD)
        mark(SA_MARKS[5]); ack(req_st_off, N)

    def read_exact(fdvar, path_lbl, stat_off, buf_off, length, tag):
        edi(fdvar); j('488d35', path_lbl); h('ba00080a00 4531d2'); sysc(257); neg()
        put(FD); stat(FD); same(stat_off, ST, (0, 8, 16, 24, 48, 88, 96, 104, 112))
        L(tag + '.read')
        edi(FD); rsi(buf_off); h('ba' + imm(length) + ' 4531d2'); sysc(17)
        h('4883f8fc'); z(tag + '.read'); h('483d' + imm(length)); nz('bad'); stat(FD); same(stat_off, ST, (0, 8, 16, 24, 48, 88, 96, 104, 112)); close(FD)

    def recover_anchor(prefix):
        cmpv(ANPEND, 0); z(prefix + '.rec.done')
        edi(ANFD); j('488d35', 'anchor-pending'); get(ANFD); h('89c2')
        j('4c8d15', 'anchor'); h('4531c0')
        cmpv(ANEXISTS, 0); nz(prefix + '.rec.commit'); h('41b801000000')
        L(prefix + '.rec.commit'); sysc(316); zero(); sync(ANFD)
        lookup_anchor('anchor', ASTAT); zero()
        setv(ANEXISTS, 1); setv(ANPEND, 0)
        L(prefix + '.rec.done')

    def commit_keyring(req_kr_off, req_an_off, exists_off, saved_kr_off,
                       saved_an_off, prefix):
        # Clean stale pending keyring and finalize/clean pending anchor only
        # after the root-signed composite request has been authenticated.
        L(prefix + '.kp.check')
        lookup('keyring-pending', PRE)
        h('4883f8fe'); z(prefix + '.kp.done'); zero()
        regular(PRE, 0o600)
        getq(PRE + 48); h('483d' + imm(KR_N)); j('0f87', 'bad')
        edi(PARENT); j('488d35', 'keyring-pending'); h('31d2'); sysc(263)
        zero(); sync(PARENT)
        L(prefix + '.kp.done')

        lookup_anchor('anchor-pending', APST)
        h('4883f8fe'); z(prefix + '.ap.done'); zero()
        regular(APST, 0o600)
        getq(APST + 48); h('483d' + imm(AN_N)); j('0f87', 'bad')
        cmpv(ANPEND, 0); z(prefix + '.ap.clean')
        edi(ANFD); j('488d35', 'anchor-pending'); get(ANFD); h('89c2')
        j('4c8d15', 'anchor'); h('4531c0')
        cmpv(ANEXISTS, 0); nz(prefix + '.ap.fin.commit'); h('41b801000000')
        L(prefix + '.ap.fin.commit'); sysc(316); zero(); sync(ANFD)
        lookup_anchor('anchor', ASTAT); zero()
        setv(ANEXISTS, 1); setv(ANPEND, 0)
        go(prefix + '.ap.done')
        L(prefix + '.ap.clean')
        edi(ANFD); j('488d35', 'anchor-pending'); h('31d2'); sysc(263)
        zero(); sync(ANFD)
        L(prefix + '.ap.done')

        # Stage synced keyring pending record.
        lookup('keyring-pending', PRE); h('4883f8fe'); nz('bad')
        edi(PARENT); j('488d35', 'keyring-pending')
        h('bac1000a00 41ba80010000'); sysc(257); neg()
        put(OUTFD); mark(KR_MARKS[0])
        rsi(req_kr_off); h('ba' + imm(KR_N)); edi(OUTFD); call('write')
        mark(KR_MARKS[1])
        if probe == 'fail-keyring-file-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(OUTFD)
        mark(KR_MARKS[2]); stat(OUTFD, PRE); regular(PRE, 0o600, KR_N)
        close(OUTFD)
        lookup('keyring-pending', ST); zero(); same(PRE, ST)

        # Stage synced anchor pending record.
        lookup_anchor('anchor-pending', APST); h('4883f8fe'); nz('bad')
        edi(ANFD); j('488d35', 'anchor-pending')
        h('bac1000a00 41ba80010000'); sysc(257); neg()
        put(OUTFD); mark(AN_MARKS[0])
        rsi(req_an_off); h('ba' + imm(AN_N)); edi(OUTFD); call('write')
        mark(AN_MARKS[1])
        if probe == 'fail-anchor-file-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(OUTFD)
        mark(AN_MARKS[2]); stat(OUTFD, APST); regular(APST, 0o600, AN_N)
        close(OUTFD)
        lookup_anchor('anchor-pending', ST); zero(); same(APST, ST)
        # Persist both pending names before committing the first record.
        sync(ANFD); sync(PARENT)

        # Commit keyring atomically, then commit anchor atomically.
        lookup('keyring', ST); cmpv(exists_off, 0); nz(prefix + '.kr.present')
        h('4883f8fe'); nz('bad'); go(prefix + '.kr.rename')
        L(prefix + '.kr.present'); zero(); same(saved_kr_off, ST)
        L(prefix + '.kr.rename'); mark(KR_MARKS[3])
        edi(PARENT); j('488d35', 'keyring-pending'); get(PARENT); h('89c2')
        j('4c8d15', 'keyring'); h('4531c0')
        cmpv(exists_off, 0); nz(prefix + '.kr.commit'); h('41b801000000')
        L(prefix + '.kr.commit'); sysc(316); zero()
        mark(KR_MARKS[4]); lookup('keyring', ST); zero(); same(PRE, ST)
        if probe == 'fail-keyring-parent-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(PARENT)
        mark(KR_MARKS[5])

        lookup_anchor('anchor', ST); cmpv(ANEXISTS, 0); nz(prefix + '.an.present')
        h('4883f8fe'); nz('bad'); go(prefix + '.an.rename')
        L(prefix + '.an.present'); zero(); same(saved_an_off, ST)
        L(prefix + '.an.rename'); mark(AN_MARKS[3])
        edi(ANFD); j('488d35', 'anchor-pending'); get(ANFD); h('89c2')
        j('4c8d15', 'anchor'); h('4531c0')
        cmpv(ANEXISTS, 0); nz(prefix + '.an.commit'); h('41b801000000')
        L(prefix + '.an.commit'); sysc(316); zero()
        mark(AN_MARKS[4]); lookup_anchor('anchor', ST); zero(); same(APST, ST)
        if probe == 'fail-anchor-parent-sync':
            h('bfffffffff'); sysc(74); zero()
        else:
            sync(ANFD)
        mark(AN_MARKS[5]); ack(req_kr_off, KR_N)

    # Exact command, parent FD3 and anchor FD4, embedded public root only.
    h('4989e7 4881ec00000800 4989e4 fc 4c89e7 31c0 b900020000 f348ab')
    extcall(GOT_INIT)
    h('85c0'); j('0f88', 'bad')
    h('49833f02'); nz('bad')
    cmds = ['status', 'activate', 'upgrade', 'rollback',
            'core-version', 'core-catalog', 'core-build', 'core-inspect',
            'keyring-status', 'keyring-bootstrap', 'keyring-update',
            'anchor-status']
    core_cmds = cmds[4:8]
    for i, cmd in enumerate(cmds):
        h('498b7710'); j('488d3d', 'arg.' + cmd); h('b9' + imm(len(cmd) + 1) + ' f3a6')
        nz('next.' + cmd); setv(MODE, i); go('authority'); L('next.' + cmd)
    go('bad')

    L('authority')
    for fd in range(5):
        h('bf' + imm(fd) + ' be01000000 31d2'); sysc(72); neg()
    h('bf05000000 beffffffff 31d2'); sysc(436); zero(); sysc(107); put(UID)
    h('bf04000000 be00000000 31d2 4531d2 4531c0'); sysc(157); zero()
    h('bf03000000'); j('488d35', 'dot'); h('ba00000b00 4531d2'); sysc(257)
    h('4883f805'); nz('bad'); put(PARENT); dircheck(PARENT, PARENTST)
    h('bf04000000'); j('488d35', 'dot'); h('ba00000b00 4531d2'); sysc(257)
    h('4883f806'); nz('bad'); put(ANFD); dircheck(ANFD, ANST)
    getq(PARENTST); h('493b8424' + imm(ANST)); nz('identity.distinct')
    getq(PARENTST + 8); h('493b8424' + imm(ANST + 8)); z('bad')
    L('identity.distinct')
    edi(PARENT); h('be06000000'); sysc(73); zero()
    edi(ANFD); h('be06000000'); sysc(73); zero()
    h('49c78424' + imm(MASK) + imm(0x1000) + ' 31ff')
    rsi(MASK); h('31d2 41ba08000000'); sysc(14); zero()
    h('bf3f000000'); sysc(95)

    # Read the root-signed keyring, raw committed state and external anchor.
    lookup('keyring', KST); h('4883f8fe'); z('kr.absent'); zero()
    setv(KEXISTS, 1); regular(KST, 0o600, KR_N)
    read_exact(PARENT, 'keyring', KST, KR, KR_N, 'kr')
    setv(REC, KR); call('auth.keyring')
    lookup('state', STATEST); h('4883f8fe'); z('st.absent'); zero()
    setv(EXISTS, 1); regular(STATEST, 0o600, N)
    read_exact(PARENT, 'state', STATEST, OLD, N, 'oldraw')
    go('st.read')
    L('st.absent'); setv(EXISTS, 0)
    L('st.read')
    go('kr.present')

    L('kr.absent'); setv(KEXISTS, 0); setv(EXISTS, 0)
    lookup('state', STATEST); h('4883f8fe'); nz('bad')
    lookup_anchor('anchor', ASTAT); h('4883f8fe'); nz('bad')
    setv(ANEXISTS, 0); setv(ANPEND, 0); go('after.kr')

    L('kr.present')
    lookup_anchor('anchor', ASTAT); h('4883f8fe'); z('an.absent'); zero()
    setv(ANEXISTS, 1); regular(ASTAT, 0o600, AN_N)
    read_exact(ANFD, 'anchor', ASTAT, AN, AN_N, 'an')
    setv(REC, AN); call('auth.anchor')
    setv(REC, AN); call('match.cur'); h('85c0'); z('an.try.pending')
    setv(ANPEND, 0); go('an.ready')

    L('an.absent'); setv(ANEXISTS, 0)
    L('an.try.pending')
    lookup_anchor('anchor-pending', APST); h('4883f8fe'); nz('an.pending.present')
    go('bad')
    L('an.pending.present'); zero(); regular(APST, 0o600, AN_N)
    read_exact(ANFD, 'anchor-pending', APST, ANP, AN_N, 'anp')
    setv(REC, ANP); call('auth.anchor')
    setv(REC, ANP); call('match.cur'); h('85c0'); z('bad')
    cmpv(ANEXISTS, 0); z('an.pending.ok')
    getq(ANP + 8); h('493b8424' + imm(AN + 8)); j('0f8e', 'bad')
    L('an.pending.ok'); setv(ANPEND, 1)
    L('an.ready')
    go('after.kr')

    L('after.kr')
    cmpv(MODE, 8); z('keyring.status')
    cmpv(MODE, 9); z('keyring.bootstrap')
    cmpv(MODE, 10); z('keyring.update')
    cmpv(MODE, 11); z('anchor.status')

    # State requires an authenticated keyring and anchored keyring+state identity.
    cmpv(KEXISTS, 0); z('no.keyring')
    cmpv(EXISTS, 0); z('old.auth.skip')
    setv(REC, OLD); call('auth')
    L('old.auth.skip')
    go('after.keyring')
    L('no.keyring')
    cmpv(MODE, 0); nz('bad')
    j('488d35', 'empty'); h('ba06000000 bf01000000'); go('emit')
    L('after.keyring')

    cmpv(MODE, 4); j('0f83', 'launch.core'); cmpv(MODE, 0); nz('mutation')
    cmpv(EXISTS, 0); z('status.empty'); getq(OLD + 24); h('4885c0')
    z('status.emit'); setv(REC, OLD); call('target')
    L('status.emit'); ack(OLD, N)
    L('status.empty'); j('488d35', 'empty'); h('ba06000000 bf01000000'); go('emit')

    L('mutation')
    read_input(NEW, N + AN_N, 'req.state')
    setv(REC, NEW); call('auth')
    setv(REC, SRAN); call('auth.anchor')
    setv(REC, SRAN); call('match.state'); h('85c0'); z('bad')
    getq(SRAN + 8)
    cmpv(ANPEND, 0); nz('st.old.pending')
    h('493b8424' + imm(AN + 8)); j('0f8e', 'bad'); go('st.seq.ok')
    L('st.old.pending')
    h('493b8424' + imm(ANP + 8)); j('0f8e', 'bad')
    L('st.seq.ok')
    setv(REC, NEW)
    getq(OLD + 8); h('4883c001'); j('0f80', 'bad'); h('493b8424' + imm(NEW + 8)); nz('bad')
    cmpv(MODE, 1); nz('not.activate')
    getq(OLD + 24); h('4885c0'); nz('bad')
    getq(NEW + 24); h('4885c0'); z('bad')
    getq(NEW + 96); h('4885c0'); nz('bad')
    call('target'); go('st.precommit')
    L('not.activate'); cmpv(MODE, 2); nz('rollback')
    getq(OLD + 24); h('4883f801'); nz('bad')
    getq(NEW + 24); h('4883f802'); nz('bad')
    getq(NEW + 96); h('4883f801'); nz('bad')
    same(OLD + 48, NEW + 104, (0, 8))
    setv(REC, OLD); call('target')
    setv(REC, NEW); call('target'); go('st.precommit')
    L('rollback')
    getq(OLD + 24); h('4885c0'); z('bad')
    getq(NEW + 96); h('4885c0'); nz('bad')
    getq(OLD + 96); h('4885c0'); z('rollback.inactive')
    getq(NEW + 24); h('4883f801'); nz('bad')
    same(OLD + 104, NEW + 48, (0, 8)); call('target'); go('st.precommit')
    L('rollback.inactive')
    getq(NEW + 24); h('4885c0'); nz('bad')
    L('st.precommit')
    recover_anchor('st')
    commit_state_anchor(NEW, SRAN, EXISTS, STATEST, ASTAT, 'st')

    # Keyring commands: authenticated bootstrap/update and root-signed status.
    L('keyring.status')
    cmpv(KEXISTS, 0); z('kr.status.empty')
    ack(KR, KR_N)
    L('kr.status.empty')
    j('488d35', 'empty'); h('ba06000000 bf01000000'); go('emit')

    L('anchor.status')
    cmpv(KEXISTS, 0); z('an.status.empty')
    cmpv(ANPEND, 0); nz('an.status.pending')
    ack(AN, AN_N)
    L('an.status.pending'); ack(ANP, AN_N)
    L('an.status.empty')
    j('488d35', 'empty'); h('ba06000000 bf01000000'); go('emit')

    L('keyring.bootstrap')
    cmpv(KEXISTS, 0); nz('bad')
    read_input(KRNEW, KR_N + AN_N, 'req.krboot')
    setv(REC, KRNEW); call('auth.keyring')
    setv(REC, KREQ_AN); call('auth.anchor')
    setv(REC, KREQ_AN); call('match.boot'); h('85c0'); z('bad')
    commit_keyring(KRNEW, KREQ_AN, KEXISTS, KST, ASTAT, 'krb')

    L('keyring.update')
    cmpv(KEXISTS, 1); nz('bad')
    read_input(KRNEW, KR_N + AN_N, 'req.krupd')
    setv(REC, KRNEW); call('auth.keyring')
    setv(REC, KREQ_AN); call('auth.anchor')
    setv(REC, KREQ_AN); call('match.upd'); h('85c0'); z('bad')
    call('kr.monotonic')
    getq(KREQ_AN + 8)
    cmpv(ANPEND, 0); nz('kru.old.pending')
    h('493b8424' + imm(AN + 8)); j('0f8e', 'bad'); go('kru.seq.ok')
    L('kru.old.pending')
    h('493b8424' + imm(ANP + 8)); j('0f8e', 'bad')
    L('kru.seq.ok')
    commit_keyring(KRNEW, KREQ_AN, KEXISTS, KST, ASTAT, 'kru')

    # Admit only authenticated active state and exact published tree, then execute
    # a sealed copy of the exact Core ELF with fixed command and empty environment.
    L('launch.core'); cmpv(EXISTS, 1); nz('bad'); getq(OLD + 24); h('4885c0'); z('bad')
    setv(REC, OLD); call('target')
    for version, (dirs, files) in profiles.items():
        cmpv(TVER, version); nz('core.read.next.' + str(version))
        core = 'r25g/pz-core' if version == 1 else 'sdk/bin/pz-core'; idx = list(files).index(core); _, n, m, d = files[core]
        get(DIRFDS + 4 * dirs.index(core.rpartition('/')[0])); put(DFD)
        setv(FMODE, 0o100000 | m); setv(SIZE, n)
        j('4c8d2d', 'file.' + str(version) + '.' + str(idx)); call('read')
        rdi(BUF); h('be' + imm(n) + ' 498d9424' + imm(DIGEST)); call('sha'); zero()
        rsi(DIGEST); j('488d3d', 'hash.' + str(version) + '.' + str(idx))
        h('b920000000 f3a6'); nz('bad'); stat(FD); call('same.file'); close(FD); go('core.seal')
        L('core.read.next.' + str(version))
    go('bad')
    L('core.seal')
    j('488d3d', 'memcore'); h('be13000000'); sysc(319); neg(); put(OUTFD)
    edi(OUTFD); rsi(BUF); get(SIZE); h('89c2'); call('write')
    edi(OUTFD); h('be40010000'); sysc(91); zero()
    edi(OUTFD); h('be09040000 ba3f000000'); sysc(72); zero()
    edi(OUTFD); h('be0a040000 31d2'); sysc(72); h('83f83f'); nz('bad')
    j('488d05', 'core.name'); h('49898424' + imm(ARGV))
    for i, cmd in enumerate(core_cmds, 4):
        cmpv(MODE, i); nz('core.next.' + cmd)
        j('488d05', 'core.' + cmd); h('49898424' + imm(ARGV + 8)); go('core.exec')
        L('core.next.' + cmd)
    go('bad')
    L('core.exec')
    edi(OUTFD); h('be03000000 ba00000800'); sysc(292); h('4883f803'); nz('bad')
    h('bf04000000 beffffffff 31d2'); sysc(436); zero()
    h('bf03000000'); j('488d35', 'null')
    h('498d9424' + imm(ARGV) + ' 4d8d9424' + imm(ENV) + ' 41b800100000'); sysc(322); go('bad')

    # Root-signed keyring authentication: magic, generation, managed parent and
    # anchor identities, canonical four-slot lifecycle, uniqueness, at least
    # one key, then root Ed25519.
    L('auth.keyring')
    get(REC); h('498d1c04'); h('4889de'); j('488d3d', 'krmagic')
    h('b908000000 f3a6'); nz('bad')
    h('488b4308 4885c0'); j('0f8e', 'bad')
    for o, po in ((16, 0), (24, 8)):
        getq(PARENTST + po); h('483b43' + f'{o:02x}'); nz('bad')
    for o, po in ((32, 0), (40, 8)):
        getq(ANST + po); h('483b43' + f'{o:02x}'); nz('bad')
    setv(COUNT, 0)
    for i in range(KR_SLOTS):
        base = KR_SLOT_BASE + i * KR_SLOT
        h('488b83' + imm(base + 8))
        h('4883f800'); z(f'krs.empty.{i}')
        h('4883f801'); z(f'krs.nonempty.{i}')
        h('4883f802'); nz('bad')
        L(f'krs.nonempty.{i}')
        h('4883bb' + imm(base) + '00'); z('bad')
        h('488db3' + imm(base + 16)); j('488d3d', 'zero32'); h('b920000000 f3a6'); z('bad')
        incv(COUNT)
        go(f'krs.next.{i}')
        L(f'krs.empty.{i}')
        h('4883bb' + imm(base) + '00'); nz('bad')
        h('488db3' + imm(base + 16)); j('488d3d', 'zero32'); h('b920000000 f3a6'); nz('bad')
        L(f'krs.next.{i}')
    cmpv(COUNT, 0); z('bad')
    for i in range(KR_SLOTS):
        for j2 in range(i + 1, KR_SLOTS):
            bi = KR_SLOT_BASE + i * KR_SLOT
            bj = KR_SLOT_BASE + j2 * KR_SLOT
            skip = f'krs.pair.{i}.{j2}'
            h('488b83' + imm(bi + 8)); h('4885c0'); z(skip)
            h('488b83' + imm(bj + 8)); h('4885c0'); z(skip)
            h('488b83' + imm(bi)); h('483b83' + imm(bj)); z('bad')
            h('488db3' + imm(bi + 16)); h('488dbb' + imm(bj + 16))
            h('b920000000 f3a6'); z('bad')
            L(skip)
    h('4883ec08 488dbb' + imm(KR_BODY) + ' 4889de ba' + imm(KR_BODY))
    j('488d0d', 'rootpub'); extcall(GOT_VERIFY); h('4883c408 85c0'); nz('bad'); h('c3')

    # Root-signed external anchor authentication: magic, positive sequence,
    # managed parent and anchor identities, positive keyring generation,
    # nonzero keyring hash, canonical state gen/hash binding, then root
    # Ed25519 over the 128-byte body.
    L('auth.anchor')
    get(REC); h('498d1c04'); h('4889de'); j('488d3d', 'anmagic')
    h('b908000000 f3a6'); nz('bad')
    h('488b4308 4885c0'); j('0f8e', 'bad')
    for o, po in ((16, 0), (24, 8)):
        getq(PARENTST + po); h('483b43' + f'{o:02x}'); nz('bad')
    for o, po in ((32, 0), (40, 8)):
        getq(ANST + po); h('483b43' + f'{o:02x}'); nz('bad')
    h('488b4330 4885c0'); j('0f8e', 'bad')
    h('488db338000000'); j('488d3d', 'zero32'); h('b920000000 f3a6'); z('bad')
    h('488b4358 4885c0'); j('0f88', 'bad'); z('an.st.absent')
    h('488db360000000'); j('488d3d', 'zero32'); h('b920000000 f3a6'); z('bad')
    go('an.st.ok')
    L('an.st.absent')
    h('488db360000000'); j('488d3d', 'zero32'); h('b920000000 f3a6'); nz('bad')
    L('an.st.ok')
    h('4883ec08 488dbb' + imm(AN_BODY) + ' 4889de ba' + imm(AN_BODY))
    j('488d0d', 'rootpub'); extcall(GOT_VERIFY); h('4883c408 85c0'); nz('bad'); h('c3')

    # Return eax=1 iff anchor at REC matches the supplied keyring record and
    # canonical keyring + state generation/hash binding.
    def emit_match(name, kr_off, state_mode):
        L(name)
        get(REC); h('498d1c04')
        getq(kr_off + 8); h('483b4330'); nz(name + '.no')
        rdi(kr_off); h('be' + imm(KR_N) + ' 498d9424' + imm(DIGEST)); call('sha')
        get(REC); h('498d1c04')
        h('488db338000000'); rdi(DIGEST); h('b920000000 f3a6'); nz(name + '.no')
        if state_mode == 'absent':
            get(REC); h('498d1c04 488b4358 4885c0'); nz(name + '.no')
            h('488db360000000'); j('488d3d', 'zero32')
            h('b920000000 f3a6'); nz(name + '.no')
        elif state_mode == 'new':
            get(REC); h('498d1c04')
            getq(NEW + 8); h('483b4358'); nz(name + '.no')
            rdi(NEW); h('be' + imm(N) + ' 498d9424' + imm(SDIGEST))
            call('sha')
            get(REC); h('498d1c04')
            h('488db360000000'); rdi(SDIGEST); h('b920000000 f3a6')
            nz(name + '.no')
        else:
            get(REC); h('498d1c04')
            cmpv(EXISTS, 0); z(name + '.absent')
            getq(OLD + 8); h('483b4358'); nz(name + '.no')
            rdi(OLD); h('be' + imm(N) + ' 498d9424' + imm(SDIGEST))
            call('sha')
            get(REC); h('498d1c04')
            h('488db360000000'); rdi(SDIGEST); h('b920000000 f3a6')
            nz(name + '.no'); go(name + '.yes')
            L(name + '.absent')
            get(REC); h('498d1c04 488b4358 4885c0'); nz(name + '.no')
            h('488db360000000'); j('488d3d', 'zero32')
            h('b920000000 f3a6'); nz(name + '.no')
            go(name + '.yes')
        L(name + '.yes'); h('b801000000 c3')
        L(name + '.no'); h('31c0 c3')

    emit_match('match.cur', KR, 'current')
    emit_match('match.state', KR, 'new')
    emit_match('match.boot', KRNEW, 'absent')
    emit_match('match.upd', KRNEW, 'current')

    # Monotonic keyring update: strictly newer generation; prior ids/keys remain,
    # revoked keys stay revoked, and newly added keys must be active.
    L('kr.monotonic')
    getq(KRNEW + 8); h('493b8424' + imm(KR + 8)); j('0f8e', 'bad')
    for i in range(KR_SLOTS):
        ob = KR + KR_SLOT_BASE + i * KR_SLOT
        empty_lbl = f'krm.old.empty.{i}'
        matched_lbl = f'krm.old.matched.{i}'
        getq(ob + 8); h('4885c0'); z(empty_lbl)
        for j2 in range(KR_SLOTS):
            nb = KRNEW + KR_SLOT_BASE + j2 * KR_SLOT
            skip = f'krm.old.{i}.skip.{j2}'
            getq(nb + 8); h('4885c0'); z(skip)
            getq(ob); h('493b8424' + imm(nb)); nz(skip)
            rsi(ob + 16); rdi(nb + 16); h('b920000000 f3a6'); nz('bad')
            active_lbl = f'krm.old.active.{i}.{j2}'
            getq(ob + 8); h('483d' + imm(2)); nz(active_lbl)
            getq(nb + 8); h('483d' + imm(2)); nz('bad')
            L(active_lbl)
            go(matched_lbl)
            L(skip)
        go('bad')
        L(matched_lbl)
        L(empty_lbl)
    for j2 in range(KR_SLOTS):
        nb = KRNEW + KR_SLOT_BASE + j2 * KR_SLOT
        empty_lbl = f'krm.new.empty.{j2}'
        ok_lbl = f'krm.new.ok.{j2}'
        getq(nb + 8); h('4885c0'); z(empty_lbl)
        for i in range(KR_SLOTS):
            ob = KR + KR_SLOT_BASE + i * KR_SLOT
            skip = f'krm.new.{j2}.oldskip.{i}'
            getq(ob + 8); h('4885c0'); z(skip)
            getq(nb); h('493b8424' + imm(ob)); z(ok_lbl)
            L(skip)
        getq(nb + 8); h('483d' + imm(1)); nz('bad')
        L(ok_lbl)
        L(empty_lbl)
    h('c3')

    # v6 release-key record authentication: magic, generation, active keyring
    # key id, parent identity, pinned profile slots, canonical constraints,
    # then Ed25519 with the selected active release key.
    L('auth')
    get(REC); h('498d1c04'); h('4889de'); j('488d3d', 'magic')
    h('b908000000 f3a6'); nz('bad')
    h('488b4308 4885c0'); j('0f8e', 'bad')
    for i in range(KR_SLOTS):
        h('488b4310'); kb = KR + KR_SLOT_BASE + i * KR_SLOT
        h('493b8424' + imm(kb)); nz(f'auth.key.next.{i}')
        getq(kb + 8); h('4883f801'); nz('bad')
        setv(KEYSLOT, i); go('auth.key.found')
        L(f'auth.key.next.{i}')
    go('bad')
    L('auth.key.found')
    for o, po in ((32, 0), (40, 8)):
        getq(PARENTST + po); h('483b43' + f'{o:02x}'); nz('bad')

    def slot(tag, ido, dev, ino, hasho, allowed):
        h('488b83' + imm(ido) + ' 4885c0'); nz(tag + '.active')
        h('488b83' + imm(dev) + ' 480b83' + imm(ino)); nz('bad')
        h('488db3' + imm(hasho)); j('488d3d', 'zero32'); h('b920000000 f3a6'); nz('bad'); go(tag + '.done')
        L(tag + '.active'); h('4883bb' + imm(ino) + '00'); z('bad')
        for v in allowed:
            h('4883bb' + imm(ido) + f'{v:02x}'); nz(tag + '.next.' + str(v))
            h('488db3' + imm(hasho)); j('488d3d', 'pin.' + str(v)); h('b920000000 f3a6')
            nz('bad'); go(tag + '.done'); L(tag + '.next.' + str(v))
        go('bad'); L(tag + '.done')

    slot('current', 24, 48, 56, 64, (1, 2))
    slot('previous', 96, 104, 112, 120, (1,))
    h('48837b6000'); z('auth.sig'); h('48837b1802'); nz('bad')
    L('auth.sig')
    for i in range(KR_SLOTS):
        get(KEYSLOT); h('4883f8' + f'{i:02x}'); z(f'auth.sig.slot.{i}')
    go('bad')
    for i in range(KR_SLOTS):
        L(f'auth.sig.slot.{i}')
        h('498d8c24' + imm(KR + KR_SLOT_BASE + i * KR_SLOT + 16)); go('auth.sig.verify')
    L('auth.sig.verify')
    h('4883ec08 488dbb' + imm(BODY) + ' 4889de ba' + imm(BODY))
    extcall(GOT_VERIFY); h('4883c408 85c0'); nz('bad'); h('c3')

    L('target'); get(REC); h('498d1c04 488b4318'); h('4883f801'); z('target.1')
    h('4883f802'); nz('bad'); go('target.2')
    for version in profiles:
        L('target.' + str(version)); setv(TVER, version)
        lookup('stage.' + str(version), ST); h('4883f8fe'); nz('bad')
        lookup('dest.' + str(version), ROOTST); zero(); own(ROOTST)
        cmpv(ROOTST + 24, 0o40700); nz('bad')
        get(REC); h('498d1c04')
        for o, st in ((48, 0), (56, 8)):
            getq(ROOTST + st); h('483b43' + f'{o:02x}'); nz('bad')
        opendir(PARENT, 'dest.' + str(version), DIRFDS)
        same(ROOTST, ST, (0, 8, 24)); edi(DIRFDS); h('be05000000'); sysc(73); zero(); call('verify.' + str(version))
        lookup('dest.' + str(version), ST); zero(); same(ROOTST, ST, (0, 8, 24)); lookup('stage.' + str(version), ST); h('4883f8fe'); nz('bad'); h('c3')

    L('emit'); call('write'); h('31ff'); go('exit')
    L('write'); h('4189ff 4989f5 4189d6')
    L('write.loop'); h('4585f6'); z('write.done')
    h('4489ff 4c89ee 4489f2'); sysc(1); h('4883f8fc'); z('write.loop')
    h('4885c0'); j('0f8e', 'bad'); h('4901c5 4129c6'); go('write.loop')
    L('write.done'); h('c3')
    L('bad'); h('bf01000000')
    L('exit'); sysc(60); h('0f0b')

    for version, (dirs, files) in profiles.items():
        suffix = str(version) + '.'
        L('verify.' + str(version))
        for i, p in enumerate(dirs):
            if i:
                opendir(DIRFDS + 4 * dirs.index(p.rpartition('/')[0]),
                        'dir.' + suffix + str(i), DIRFDS + 4 * i, 'bad', mode=dm[version][p])
            count = sum(x.rpartition('/')[0] == p for x in dirs[1:]) + sum(x.rpartition('/')[0] == p for x in files)
            get(DIRFDS + 4 * i); put(DFD); setv(COUNT, count); call('count')
        for i, (p, (_, n, m, d)) in enumerate(files.items()):
            get(DIRFDS + 4 * dirs.index(p.rpartition('/')[0])); put(DFD)
            setv(FMODE, 0o100000 | m); setv(SIZE, n)
            j('4c8d2d', 'file.' + suffix + str(i)); call('read')
            rdi(BUF); get(SIZE); h('89c6 498d9424' + imm(DIGEST)); call('sha'); zero('bad')
            rsi(DIGEST); j('488d3d', 'hash.' + suffix + str(i))
            h('b920000000 f3a6'); nz('bad'); stat(FD); call('same.file'); get(FD); h('89c7'); call('sync.target'); close(FD)
        for i in reversed(range(len(dirs))):edi(DIRFDS + 4*i); call('sync.target')
        edi(PARENT); call('sync.target'); h('c3')

    L('read'); edi(DFD); h('4c89ee 498d9424' + imm(PRE) + ' 41ba00010000'); sysc(262)
    zero('bad'); own(PRE, 'bad')
    get(FMODE); h('413b8424' + imm(PRE + 24)); nz('bad')
    h('4983bc24' + imm(PRE + 16) + '01'); nz('bad')
    get(SIZE); h('493b8424' + imm(PRE + 48)); nz('bad')
    edi(DFD); h('4c89ee ba00080a00 4531d2'); sysc(257); neg('bad'); put(FD); stat(FD, label='bad')
    call('same.file')
    L('pread'); edi(FD); rsi(BUF); get(SIZE); h('89c2 4531d2'); sysc(17)
    h('4883f8fc'); z('pread'); h('413b8424' + imm(SIZE)); nz('bad'); h('c3')

    L('same.file')
    same(PRE, ST, (0, 8, 16, 24, 48, 88, 96, 104, 112)); h('c3')
    # Mutating commands must fsync each authenticated file and directory before
    # committing state. Read-only status and Core commands never fsync.
    L('sync.target'); cmpv(MODE, 0); z('sync.target.done'); cmpv(MODE, 4); j('0f83', 'sync.target.done')
    sysc(74); zero(); L('sync.target.done'); h('c3')
    L('count'); edi(DFD); rsi(DENTS); h('ba00200000'); sysc(217)
    h('4883f8fc'); z('count'); neg('bad'); h('4885c0'); z('count.end')
    h('4989c0'); rsi(DENTS); h('4989f1')
    L('count.record'); h('4983f818'); j('0f82', 'bad')
    h('410fb74110 83f818'); j('0f82', 'bad'); h('4c39c0'); j('0f87', 'bad')
    h('418079132e'); nz('count.entry'); h('4180791400'); z('count.next')
    h('418079142e'); nz('count.entry'); h('4180791500'); z('count.next')
    L('count.entry'); cmpv(COUNT, 0); z('bad'); h('41ff8c24' + imm(COUNT))
    L('count.next'); h('4901c1 4929c0'); nz('count.record'); go('count')
    L('count.end'); cmpv(COUNT, 0); nz('bad'); h('c3')

    L('sha'); a.b.extend(C.sha_body())
    data = [
        ('dot', b'.'), ('state', STATE.encode()), ('pending', PENDING.encode()),
        ('keyring', KEYRING.encode()), ('keyring-pending', KPENDING.encode()),
        ('anchor', ANCHOR.encode()), ('anchor-pending', APENDING.encode()),
        ('dest.1', A.DEST.encode()), ('dest.2', C.DEST.encode()),
        ('stage.1', A.STAGE.encode()), ('stage.2', C.STAGE.encode()),
        ('magic', MAGIC), ('krmagic', KR_MAGIC), ('anmagic', AN_MAGIC),
        ('pin.1', bytes.fromhex(A.CHASH)), ('pin.2', bytes.fromhex(C.CHASH)),
        ('zero32', bytes(32)), ('empty', b'EMPTY\n'), ('null', b''),
        ('memcore', b'pz-dbes-core'), ('core.name', b'pz-core'),
    ]
    for label, b in data:
        L(label); a.b.extend(b + (b'\0' if label != 'zero32' else b''))
    L('rootpub'); a.b.extend(ROOTPUB)
    for cmd in cmds:
        L('arg.' + cmd); a.b.extend(cmd.encode() + b'\0')
    for cmd in core_cmds:
        L('core.' + cmd); a.b.extend(cmd[5:].encode() + b'\0')
    for version, (dirs, files) in profiles.items():
        suffix = str(version) + '.'
        for i, p in enumerate(dirs[1:], 1):
            L('dir.' + suffix + str(i)); a.b.extend(p.rpartition('/')[2].encode() + b'\0')
        for i, (p, (_, n, m, d)) in enumerate(files.items()):
            L('file.' + suffix + str(i)); a.b.extend(p.rpartition('/')[2].encode() + b'\0')
            L('hash.' + suffix + str(i)); a.b.extend(bytes.fromhex(d))
    return dynamic_elf(bytearray(a.finish()), ext_fix)


if __name__ == '__main__':
    out = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else R
    probe = sys.argv[2] if len(sys.argv) > 2 else None
    b = layout(probe)
    name = 'dbes-transition-11' if probe is None else 'dbes-transition-11-' + probe
    (out / name).write_bytes(b)
    (out / (name + '.hex')).write_text(b.hex(' ') + '\n')
    (out / name).chmod(0o755)
    print(len(b), hashlib.sha256(b).hexdigest())
