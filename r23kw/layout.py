"""KW literal x86-64 lifecycle, pinned KT FD verifier; layout only."""
import hashlib,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
# Layout-only helper: pack literal instruction bytes, named offsets and rel32.
def imm(n):return struct.pack('<I',n).hex()
class Image:
    def __init__(self): self.b=bytearray();self.labels={};self.fixes=[]
    def h(self,s):self.b.extend(bytes.fromhex(s))
    def label(self,s):
        assert s not in self.labels
        self.labels[s]=len(self.b)
    def rel(self,op,s):
        self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
    def finish(self):
        for off,s in self.fixes:struct.pack_into('<i',self.b,off,self.labels[s]-off-4)
        return bytes(self.b)
def elf(code):
    size=176+len(code)
    return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def layout(phase=None):
    assert phase in (None,"created","written","file-synced","renamed","directory-synced","before-unlink","after-unlink","after-sync","seed-sealed","child-fd")
    parser=(R.parent/"r23kb/state-check").read_bytes()
    assert len(parser)==959 and hashlib.sha256(parser).hexdigest()=="90ea20dfe553932fe87c8ecdd2de11443eca9cd619a7200ed691da87bf17c3c5"
    # Published isolated parser, from its parse label through its local constants.
    parser=parser[176+179:]
    probe=lifecycle_probe=wait_probe=False
    verifier=(R.parent/'r23b/verify-profile').read_bytes()
    launcher=(R.parent/'r23c/launch-static').read_bytes()
    assert (len(verifier),hashlib.sha256(verifier).hexdigest())==(4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d')
    assert (len(launcher),hashlib.sha256(launcher).hexdigest())==(3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a')
    fdverifier=(R.parent/'r23kt/verify-profile-fd').read_bytes()
    assert (len(fdverifier),hashlib.sha256(fdverifier).hexdigest())==(6605,'d806e1fce8fc4ba5010dab2eeea5fed971a9ab61ce1ab002199971653d6a5d83')
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);neg=lambda t:j('0f88',t);call=lambda t:j('e8',t)
    ROOT,STAGE,TOOLS,UID,GENLEN,NAME,GEN,STATEEND,FD,COUNT,REF,SIZE,VFD,LFD,CHILD,PIDFD,STATUS,PLEN,DLEN,SELECT,ARG,MODE,EXECFD=range(0,184,8)
    EXPECTED=PLEN; CURRENT=DLEN; CANDIDATE=SELECT; OUTLEN=ARG; NEW=0x700; OLDNAME=0x680
    PARENT_PID=184; DEADLINE=192; TIMERFD=200; PROFILE=208; MASK=0x2a0; TS=0x2b0; ITIMER=0x2c0
    STAT=0x100; PRESTAT=0x300; ARGV=0x200; POLL=0x240; ACT=0x280; STATE=0x400; GENBUF=0x600; PPATH=0x800; DPATH=0x1800; BUF=0x2800
    def save(off):h('49898424'+imm(off)) # rax
    def get(off):h('498b8424'+imm(off))
    def edi(off):h('418bbc24'+imm(off))
    def rsi(off):h('498bb424'+imm(off))
    def ptr(off):h('498db424'+imm(off))
    def rdi_ptr(off):h('498dbc24'+imm(off))
    def set32(off,n):h('41c78424'+imm(off)+imm(n))
    def set64zero(off):h('49c78424'+imm(off)+'00000000')
    def check0():h('4885c0');nz('reject')
    def syscall(n):h('b8'+imm(n)+' 0f05')
    def open_dir(off,label,root=False):
        if root:h('bf9cffffff')
        else:edi(off)
        j('488d35',label);j('488d15','root.how' if root else 'dir.how')
        h('41ba18000000');syscall(437);h('4885c0');neg('reject')
    def close(off):edi(off);syscall(3);check0()
    def fstat(off):
        edi(off);ptr(STAT);syscall(5);check0()
    def mode(n):h('4181bc24'+imm(STAT+24)+imm(n));nz('reject')
    def owner():get(UID);h('413b8424'+imm(STAT+28));nz('reject')
    def precheck(dirfd,label,expected_mode):
        edi(dirfd);j('488d35',label);h('498d9424'+imm(STAT)+' 41ba00010000');syscall(262);check0()
        mode(expected_mode);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
        ptr(STAT);rdi_ptr(PRESTAT);h('b912000000 fc f348a5')
    def same_inode():
        for offset in (0,8,16,24,48):
            get(PRESTAT+offset);h('493b8424'+imm(STAT+offset));nz('reject')
    def dircheck(off):
        fstat(off);mode(0o40700);owner()
    def compare_const(label,n):
        j('488d3d',label);h('b9'+imm(n)+' fc f3a6');nz('reject')
    def cmp_arg(idx,label,n,fail):
        h('498bb5'+imm(8+idx*8));j('488d3d',label);h('b9'+imm(n)+' fc f3a6');nz(fail)
    def store_addr(off,label):
        j('488d05',label);save(off)
    diagnostics={k:b'lifecycle refused or acknowledgement uncertain: '+k.encode()+b'\n' for k in ('usage','identity','parent','state','stage','verify','pending','publication','clock','lock.timeout','verify.timeout')}
    def diag(k):
        j('4c8d35','diag.'+k);h('41bf'+imm(len(diagnostics[k])))
    # MODE=1 activate, 2 status, 3 recover, 4 rollback. Exact argc before argv access.
    diag('usage');h('4989e5 49837d0003');j('0f82','reject')
    h('4881ec00600000 4989e4 fc');rdi_ptr(0);h('31c0 b9000c0000 f348ab')
    for fd in range(3):
        h('bf'+imm(fd)+' be01000000 31d2');syscall(72);h('4885c0');neg('reject')
    for op,n,argc,opmode,nextlabel in (
        ('activate',9,5,1,'op.status'),('status',7,3,2,'op.recover'),
        ('recover',8,3,3,'op.rollback'),('rollback',9,4,4,'reject')):
        cmp_arg(2,op,n,nextlabel)
        h('49837d00'+f'{argc:02x}');nz('reject');set32(MODE,opmode);j('e9','op.ready')
        if nextlabel!='reject':L(nextlabel)
    L('op.ready')
    syscall(107);save(UID)
    # Reset CHLD (reap), INT and TERM (explicit lifecycle policy), then unblock INT/TERM.
    rdi_ptr(ACT);h('31c0 b904000000 f348ab')
    for sig in (17,2,15):
        h('bf'+imm(sig));ptr(ACT);h('31d2 41ba08000000');syscall(13);check0()
    set32(MASK,0x4002);set32(MASK+4,0)
    h('bf01000000');ptr(MASK);h('31d2 41ba08000000');syscall(14);check0()
    # Single absolute CLOCK_MONOTONIC deadline (10 seconds, signed nanoseconds).
    diag('clock');call('now');h('4885c0');neg('reject')
    h('48ba'+struct.pack('<Q',10_000_000_000).hex()+' 4801d0');j('0f80','reject');save(DEADLINE)
    # Arm absolute timer once, before any potentially long operation. Zero interval,
    # absolute expiration in CLOCK_MONOTONIC timespec. CLOEXEC, no timer reads.
    set64zero(ITIMER);set64zero(ITIMER+8)
    h('31d2 b900ca9a3b 48f7f1');save(ITIMER+16);h('49899424'+imm(ITIMER+24))
    h('bf01000000 be00000800');syscall(283);h('4885c0');neg('reject');save(TIMERFD)
    edi(TIMERFD);h('be01000000 498d9424'+imm(ITIMER)+' 4531d2');syscall(286);check0()
    # Exact CLI decimal, 0..2^63-2. Canonical string retained for comparison.
    h('4183bc24'+imm(MODE)+'02');z('identity.done')
    h('4183bc24'+imm(MODE)+'03');z('identity.done')
    diag('identity')
    h('498b7520 4889f0');save(GEN);h('31c0 31d2')
    h('803e30');nz('gen.digit');h('807e0100');nz('reject')
    L('gen.digit');h('0fb60e 83e930 83f909');j('0f87','reject')
    h('486bc00a');j('0f80','reject');h('4801c8');j('0f80','reject')
    h('48ffc6 48ffc2 803e00');nz('gen.digit')
    h('48b9ffffffffffffff7f 4839c8');z('reject')
    save(EXPECTED);h('4889d0');save(GENLEN)
    h('4183bc24'+imm(MODE)+'01');nz('identity.done')
    h('498b7528 4889f0');save(CANDIDATE);call('name');h('807e2a00');nz('reject')
    L('identity.done')
    # Parent may be relative to original cwd; same openat2 no-symlink/magiclink walk,
    # owner-only directory check, lock and canonical getcwd.
    diag('parent');h('498b7510 bf9cffffff');j('488d15','root.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(ROOT);dircheck(ROOT)
    # Never enter a blocking flock. Check absolute budget before and after acquisition,
    # retry EAGAIN with a bounded sleep, EINTR with a fresh remaining-time sample.
    L('lock.try');call('remaining');h('4885c0');neg('reject');z('lock.expired')
    edi(ROOT);h('be06000000 4183bc24'+imm(MODE)+'02');nz('lock.mode');h('be05000000');L('lock.mode');syscall(73);h('4885c0');z('lock.acquired')
    h('4883f8fc');z('lock.try');h('4883f8f5');nz('reject')
    call('remaining');h('4885c0');neg('reject');z('lock.expired')
    # Absolute sleep to min(now+10ms, deadline). A scheduler stop before
    # clock_nanosleep cannot start a stale relative delay after resume.
    h('498b9424'+imm(DEADLINE)+' 4829c2')
    h('483d80969800');j('0f86','lock.delay.ready');h('b880969800')
    L('lock.delay.ready');h('4801d0 31d2 b900ca9a3b 48f7f1');save(TS);h('49899424'+imm(TS+8))
    h('bf01000000 be01000000 498d9424'+imm(TS)+' 4531d2');syscall(230)
    h('4885c0');z('lock.try');h('4883f8fc');z('lock.try');j('e9','reject')
    L('lock.expired');diag('lock.timeout');j('e9','reject')
    L('lock.acquired');call('remaining');h('4885c0');neg('reject');z('lock.expired')
    # Canonical state metadata; only pre-open ENOENT counts as empty.
    diag('state');set64zero(CURRENT)
    edi(ROOT);j('488d35','state.path');h('498d9424'+imm(STAT)+' 41ba00010000');syscall(262)
    h('4883f8fe');z('state.missing');check0()
    mode(0o100600);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
    ptr(STAT);rdi_ptr(PRESTAT);h('b912000000 fc f348a5')
    edi(ROOT);j('488d35','state.path');j('488d15','read.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
    fstat(FD);same_inode();mode(0o100600);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
    get(STAT+48);h('4885c0');z('reject');h('483d00020000');j('0f87','reject');save(SIZE)
    # Clear state buffer so truncated input cannot match uninitialized memory.
    rdi_ptr(STATE);h('31c0 b940000000 f348ab')
    call('read.exact.state');close(FD)
    # Exact parser returns generation, current, previous. Read operations copy the
    # original canonical bytes; mutations compare generation and choose target.
    ptr(STATE);get(SIZE);h('4889c2');call('canonical.parse');h('4885c0');neg('reject')
    h('4183bc24'+imm(MODE)+'02');z('read.current')
    h('4183bc24'+imm(MODE)+'03');z('read.current')
    h('493b8424'+imm(EXPECTED));nz('reject')
    h('4183bc24'+imm(MODE)+'04');z('rollback.select')
    # Activation retains current in OLDNAME for next previous, rejects same stage.
    h('4889d6');rdi_ptr(OLDNAME);h('b92a000000 fc f3a4 c60700')
    rdi_ptr(OLDNAME);h('4889f8');save(CURRENT);save(NAME)
    rsi(CURRENT);h('498bbc24'+imm(CANDIDATE)+' b92a000000 fc f3a6');z('reject')
    call('verify.stage');j('e9','candidate.verify')
    L('rollback.select');h('4885c9');z('reject')
    h('4889ce');rdi_ptr(OLDNAME);h('b92a000000 fc f3a4 c60700')
    rdi_ptr(OLDNAME);h('4889f8');save(CANDIDATE);j('e9','candidate.verify')
    L('read.current');h('4889d6');rdi_ptr(OLDNAME);h('b92a000000 fc f3a4 c60700')
    # Copy raw pointer before verification overwrites SIZE; keep NEW independent.
    ptr(STATE);rdi_ptr(NEW);get(SIZE);save(OUTLEN);h('4889c1 fc f3a4')
    rdi_ptr(OLDNAME);h('4889f8');save(NAME);call('verify.stage');j('e9','read.ready')
    L('state.missing')
    h('4183bc24'+imm(MODE)+'04');z('reject')
    h('4183bc24'+imm(MODE)+'01');nz('read.empty')
    get(EXPECTED);h('4885c0');nz('reject');j('e9','candidate.verify')
    L('read.empty');j('488d35','empty.state');rdi_ptr(NEW);h('b9'+imm(48)+' fc f3a4');set32(OUTLEN,48)
    L('read.ready');call('remaining');h('4885c0');j('0f8e','reject')
    h('4183bc24'+imm(MODE)+'02');z('ack');j('e9','pending')
    L('candidate.verify');get(CANDIDATE);save(NAME);call('verify.stage')
    # Canonical new record (activation retains current, rollback clears previous).
    rdi_ptr(NEW)
    def append(label,n):j('488d35',label);h('b9'+imm(n)+' f3a4')
    append('state.prefix',12);rsi(CANDIDATE);h('b92a000000 f3a4');append('state.middle',15)
    get(EXPECTED);h('48ffc0 31c9 bb0a000000')
    L('decimal.loop');h('31d2 48f7f3 80c230 52 48ffc1 4885c0');nz('decimal.loop')
    L('decimal.copy');h('58 aa 48ffc9');nz('decimal.copy')
    append('state.previous',12);get(CURRENT);h('4885c0');z('new.null')
    h('b022 aa');rsi(CURRENT);h('b92a000000 f3a4 b022 aa');j('e9','new.end')
    L('new.null');append('null',4);L('new.end');append('state.suffix',2)
    ptr(NEW);h('4889f8 4829f0');save(OUTLEN)
    def checkpoint(name):
        if phase==name:
            syscall(39);h('89c7 be13000000');syscall(62);check0()
    L('pending')
    # Refuse unsafe pending entries, never follow them.
    diag('pending');call('remaining');h('4885c0');j('0f8e','reject');edi(ROOT);j('488d35','pending.path');h('498d9424'+imm(STAT)+' 41ba00010000');syscall(262)
    h('4883f8fe');z('pending.clean');check0()
    h('418b8424'+imm(STAT+24)+' 25'+imm(0xffffffff^0o600)+' 3d'+imm(0o100000));nz('reject')
    owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
    get(STAT+48);h('483d00020000');j('0f87','reject')
    checkpoint('before-unlink')
    edi(ROOT);j('488d35','pending.path');h('31d2');syscall(263);check0()
    checkpoint('after-unlink')
    edi(ROOT);syscall(74);check0()
    h('4183bc24'+imm(MODE)+'03');z('recover.synced');j('e9','publish')
    L('pending.clean');h('4183bc24'+imm(MODE)+'03');nz('publish')
    edi(ROOT);syscall(74);check0()
    L('recover.synced');checkpoint('after-sync');j('e9','ack')
    L('publish');diag('publication')
    # Deadline is admission/verification only; once publication starts no deadline abort.
    edi(ROOT);j('488d35','pending.path');j('488d15','pending.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
    checkpoint('created')
    edi(FD);h('be80010000');syscall(91);check0()
    ptr(NEW);h('4989f0');get(OUTLEN);h('4989c1');call('write.all')
    checkpoint('written');edi(FD);syscall(74);check0();checkpoint('file-synced');close(FD)
    edi(ROOT);j('488d35','pending.path');h('89fa');j('4c8d15','state.path');syscall(264);check0()
    checkpoint('renamed');edi(ROOT);syscall(74);check0();checkpoint('directory-synced')
    L('ack');close(ROOT);h('31ff');j('488d35','sigpipe.mask');h('31d2 41ba08000000');syscall(14);check0();set32(FD,1);ptr(NEW);h('4989f0');get(OUTLEN);h('4989c1');call('write.all')
    h('31ff');j('e9','exit')
    L('canonical.parse');a.b.extend(parser)
    L('verify.stage');diag('stage')
    # Open active stage relative to locked parent, require exact count 2. Known children then opened.
    edi(ROOT);rsi(NAME);j('488d15','dir.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(STAGE);dircheck(STAGE)
    edi(STAGE);h('ba02000000');call('dir.count')
    open_dir(STAGE,'tools');save(TOOLS);dircheck(TOOLS);edi(TOOLS);h('ba02000000');call('dir.count')
    # Hold the profile directory for FD-native KT; exact installed B/C only compared, never executed.
    open_dir(STAGE,'profile');save(PROFILE);dircheck(PROFILE)
    # Exact read-only tool validation; no unnecessary executable copy of installed tools.
    for label,blob in (('verifier',verifier),('launcher',launcher)):
        precheck(TOOLS,label+'.path',0o100755)
        edi(TOOLS);j('488d35',label+'.path');j('488d15','read.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
        fstat(FD);same_inode();mode(0o100755);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
        h('4981bc24'+imm(STAT+48)+imm(len(blob)));nz('reject')
        set32(SIZE,len(blob));j('488d05',label+'.bytes');save(REF);call('compare.tool')
    close(TOOLS);diag('verify')
    # Independently seal and read back the exact KT executable, then pass held profile FD3.
    set32(SIZE,len(fdverifier));j('488d05','fdverifier.bytes');save(REF);call('seal.seed');save(EXECFD)
    checkpoint('seed-sealed')
    store_addr(ARGV,'fdverifier.path');set64zero(ARGV+8);set64zero(ARGV+16)
    call('child');h('85c0');nz('reject');close(EXECFD);close(PROFILE);close(STAGE);h('c3')
    L('reject');call('diagnostic');h('bf01000000');L('exit');syscall(60);h('0f0b')
    # Fixed best-effort stderr, never echo arguments. Skip non-writable stderr,
    # block SIGPIPE for a closed-reader race, no change to open-file flags.
    # Works before main frame allocation; child sets R14=0 to remain silent.
    L('diagnostic');h('4d85f6');z('diagnostic.end')
    h('6a02 c744240404000000 4889e7 be01000000 31d2');syscall(7)
    h('0fb7542406 4883c408 83f801');nz('diagnostic.end');h('f7c204000000');z('diagnostic.end')
    h('31ff');j('488d35','sigpipe.mask');h('31d2 41ba08000000');syscall(14);h('4885c0');nz('diagnostic.end')
    h('bf02000000 4c89f6 4489fa');syscall(1)
    L('diagnostic.end');h('c3')
    # now -> signed monotonic ns, or -1 on failure/overflow. No rejection inside
    # time helpers: the parent must kill/reap if a child is outstanding.
    L('now');h('bf01000000');ptr(TS);syscall(228);h('4885c0');nz('clock.error')
    get(TS);h('4885c0');neg('clock.error')
    h('4981bc24'+imm(TS+8)+'00ca9a3b');j('0f83','clock.error')
    h('4869c000ca9a3b');j('0f80','clock.error')
    h('49038424'+imm(TS+8));j('0f80','clock.error');h('c3')
    L('clock.error');h('48c7c0ffffffff c3')
    # remaining -> positive ns, zero on expiry, -1 on clock failure.
    L('remaining');call('now');h('4885c0');neg('remaining.done')
    h('498b9424'+imm(DEADLINE)+' 4829c2 4889d0 4885c0');j('0f8f','remaining.done')
    h('31c0');L('remaining.done');h('c3')
    # Validate 42-byte stage basename, RSI preserved; no reads beyond NUL in prefix/digits.
    L('name');h('56');compare_const('stage.prefix',10)
    h('b920000000');L('name.loop');h('0fb606 83f830');j('0f82','reject');h('83f839');j('0f86','name.next');h('83f861');j('0f82','reject');h('83f866');j('0f87','reject')
    L('name.next');h('48ffc6 ffc9');nz('name.loop');h('5e c3')
    # Count known entries, excluding . and ..; FD EDI, count EDX, no path reopen.
    L('dir.count')
    h('4189bc24'+imm(FD)+' 41899424'+imm(COUNT))
    L('dir.read');edi(FD);ptr(BUF);h('ba00200000');syscall(217);h('4883f8fc');z('dir.read');h('4885c0');neg('reject');z('dir.done')
    h('4989c0');ptr(BUF);h('4989f1')
    L('dir.record');h('4983f818');j('0f82','reject');h('410fb74110 83f818');j('0f82','reject');h('4c39c0');j('0f87','reject')
    h('418079132e');nz('dir.entry');h('4180791400');z('dir.next');h('418079142e');nz('dir.entry');h('4180791500');z('dir.next')
    L('dir.entry');h('4183bc24'+imm(COUNT)+'00');z('reject');h('41ff8c24'+imm(COUNT))
    L('dir.next');h('4901c1 4929c0');nz('dir.record');j('e9','dir.read')
    L('dir.done');h('4183bc24'+imm(COUNT)+'00');nz('reject');h('c3')
    # exact bounded read to state or blob buffer, require EOF
    L('read.exact.state');ptr(STATE);j('e9','read.start')
    L('read.exact');ptr(BUF)
    L('read.start');h('4989f0');get(SIZE);h('4989c1')
    L('read.loop');h('4d85c9');z('read.eof');edi(FD);h('4c89c6 4c89ca');syscall(0);h('4883f8fc');z('read.loop');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','read.loop')
    L('read.eof');edi(FD);ptr(STAT);h('ba01000000');syscall(0);h('4883f8fc');z('read.eof');check0();h('c3')
    # Read staged tool; exact byte compare to pinned installed bytes.
    L('compare.tool');call('read.exact');close(FD);ptr(BUF);h('498bbc24'+imm(REF)+' 498b8c24'+imm(SIZE)+' fc f3a6');nz('reject');h('c3')
    L('seal.seed');j('488d3d','mem.name');h('be13000000');syscall(319);h('4885c0');neg('reject');save(FD)
    rsi(REF);h('4989f0');get(SIZE);h('4989c1')
    call('write.all')
    L('written');edi(FD);h('be40010000');syscall(91);check0()
    edi(FD);h('be09040000 ba3f000000');syscall(72);check0()
    edi(FD);h('be0a040000 31d2');syscall(72);h('4883f83f');nz('reject')
    fstat(FD);mode(0o100500);get(SIZE);h('493b8424'+imm(STAT+48));nz('reject')
    edi(FD);h('31f6 31d2');syscall(8);check0();call('read.exact')
    ptr(BUF);h('498bbc24'+imm(REF)+' 498b8c24'+imm(SIZE)+' fc f3a6');nz('reject');get(FD);h('c3')
    L('write.all');h('4d85c9');z('write.done')
    edi(FD);h('4c89c6 4c89ca');syscall(1);h('4883f8fc');z('write.all');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','write.all')
    L('write.done');h('c3')
    # Fork; child closes ambient descriptors on exec and invokes exact sealed FD. Parent pidfd waits and reaps.
    L('child');call('remaining');h('4885c0');neg('reject');z('child.expired')
    syscall(39);save(PARENT_PID);syscall(57);h('4885c0');neg('reject');z('child.exec');save(CHILD)
    edi(CHILD);h('31f6');syscall(434);h('4885c0');neg('child.kill.fail');save(PIDFD)
    h('41898424'+imm(POLL));set32(POLL+4,1)
    # Poll direct pidfd plus one immutable absolute timerfd. No relative wait
    # computed from a stale pre-syscall clock sample; timer readiness wins.
    get(TIMERFD);h('41898424'+imm(POLL+8));set32(POLL+12,1)
    L('child.poll');call('remaining');h('4885c0');neg('child.kill.error');z('child.kill.timeout')
    if wait_probe:
        syscall(39);h('89c7 be13000000');syscall(62);check0()
    rdi_ptr(POLL);h('be02000000 baffffffff');syscall(7)
    h('4883f8fc');z('child.poll');h('4885c0');j('0f8e','child.kill.error')
    h('41f78424'+imm(POLL+12)+'00000100');nz('child.kill.timeout')
    h('41f78424'+imm(POLL+12)+'0000ffff');nz('child.kill.error')
    h('41f78424'+imm(POLL+4)+'00000100');z('child.kill.error')
    call('remaining');h('4885c0');neg('child.kill.error');z('child.kill.timeout')
    edi(PIDFD);syscall(3);call('reap');h('c3')
    L('child.kill.timeout');edi(PIDFD);syscall(3);call('kill.reap')
    # Before fork or after reaping: distinguish verifier and target phase.
    L('child.expired');diag('verify.timeout');j('e9','reject')
    L('child.kill.error');edi(PIDFD);syscall(3)
    L('child.kill.fail');call('kill.reap');j('e9','reject')
    L('kill.reap');edi(CHILD);h('be09000000');syscall(62);call('reap');h('c3')
    L('reap');edi(CHILD);ptr(STATUS);h('31d2 4531d2');syscall(61);h('4883f8fc');z('reap');h('493b8424'+imm(CHILD));nz('reject')
    get(STATUS);h('89c2 83e27f');nz('signaled');h('c1e808 25ff000000 c3')
    L('signaled');h('8d8280000000 c3')
    L('child.exec');h('4531f6') # child setup refuses silently
    # Test-only markers/stop: no production checkpoint or output.
    def stop(label):
        h('bf02000000');j('488d35',label);h('ba01000000');syscall(1);h('4883f801');nz('reject')
        syscall(39);h('89c7 be13000000');syscall(62);check0()
    if lifecycle_probe:stop('mark.pre')
    # PR_SET_PDEATHSIG(SIGKILL); detect the fork-to-prctl race before any executable launch.
    h('bf01000000 be09000000 31d2 4531d2 4531c0');syscall(157);check0()
    syscall(110);h('493b8424'+imm(PARENT_PID));nz('reject')
    if lifecycle_probe:stop('mark.armed')
    h('bf03000000 beffffffff ba04000000');syscall(436);check0()
    edi(PROFILE);h('be03000000');syscall(33);h('4883f803');nz('reject')
    checkpoint('child-fd')
    h('bf26000000 be01000000 31d2 4531d2 4531c0');syscall(157);check0()
    call('remaining');h('4885c0');j('0f8e','reject') # silent pre-exec expiry/clock failure
    edi(EXECFD);j('488d35','empty');h('498d9424'+imm(ARGV));j('4c8d15','env');h('41b800100000');syscall(322);j('e9','reject')
    for label,data in {
        'root.how':struct.pack('<QQQ',0x90000,0,6),'dir.how':struct.pack('<QQQ',0x90000,0,15),
        'activate':b'activate\0','status':b'status\0','recover':b'recover\0','rollback':b'rollback\0','empty.state':b'{"current":null,"generation":0,"previous":null}\n','pending.path':b'.pz-active.pending\0','pending.how':struct.pack('<QQQ',0xa00c1,0o600,15),
        'read.how':struct.pack('<QQQ',0x80800,0,15),'state.path':b'.pz-active\0',
        'state.prefix':b'{"current":"','state.middle':b'","generation":','state.previous':b',"previous":',
        'null':b'null','state.suffix':b'}\n','stage.prefix':b'.pz-stage-','tools':b'tools\0','profile':b'profile\0',
        'v0':b'1.0\0','v1':b'1.1\0','pkg0':b'profile/lib/network-sdk-v1.0.bin\0','pkg1':b'profile/lib/network-sdk-v1.1.bin\0',
        'verifier.path':b'verify-profile\0','launcher.path':b'launch-static\0','mem.name':b'pz-kw-fd-verifier\0','fdverifier.path':b'verify-profile-fd\0','empty':b'\0','env':bytes(8),
        'verifier.bytes':verifier,'launcher.bytes':launcher,'fdverifier.bytes':fdverifier,
        'sigpipe.mask':struct.pack('<Q',1<<12),
        **{'diag.'+k:v for k,v in diagnostics.items()},
        **({'mark.pre':b'P','mark.armed':b'A'} if lifecycle_probe else {}),
        **{'selector'+str(i):n.encode()+b'\0' for i,n in enumerate(('store-check','store-commit','store-get','store-recover','store-snapshot','local-exchange'))},
        **{'mode'+str(i):m.encode()+b'\0' for i,m in enumerate(('a','b','f'))}
    }.items():L(label);a.b.extend(data)
    return elf(a.finish())
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'lifecycle-native'
    b=layout(sys.argv[2] if len(sys.argv)>2 else None);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())

