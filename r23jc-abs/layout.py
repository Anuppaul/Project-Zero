"""Literal x86-64 bytes; only rel32, immediate data, and ELF packing."""
import hashlib,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22i'))
from sha import Image,imm
def elf(code):
    size=176+len(code)
    return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def layout(probe=False,lifecycle_probe=False,wait_probe=False):
    verifier=(R.parent/'r23b/verify-profile').read_bytes()
    launcher=(R.parent/'r23c/launch-static').read_bytes()
    assert (len(verifier),hashlib.sha256(verifier).hexdigest())==(4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d')
    assert (len(launcher),hashlib.sha256(launcher).hexdigest())==(3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a')
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);neg=lambda t:j('0f88',t);call=lambda t:j('e8',t)
    ROOT,STAGE,TOOLS,UID,GENLEN,NAME,GEN,STATEEND,FD,COUNT,REF,SIZE,VFD,LFD,CHILD,PIDFD,STATUS,PLEN,DLEN,SELECT,ARG,MODE,EXECFD=range(0,184,8)
    PARENT_PID=184; DEADLINE=192; TIMERFD=200; MASK=0x2a0; TS=0x2b0; ITIMER=0x2c0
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
    diagnostics={k:('active launch refused: '+v+'\n').encode() for k,v in {
        'usage':'usage','identity':'invalid generation or stage','parent':'parent directory or lock',
        'state':'committed identity or state','argument':'unsupported selector or storage path',
        'stage':'stage or tool integrity','verify':'profile verification','launch':'native launch coordination',
        'timeout':'target timed out; effects may be committed',
        'lock.timeout':'parent lock admission timed out','verify.timeout':'profile verification timed out',
        'clock':'monotonic deadline initialization'}.items()}
    def diag(k):
        j('4c8d35','diag.'+k);h('41bf'+imm(len(diagnostics[k])))
    # argc 6 or 7 (program, parent, generation, stage, selector, arg, optional mode)
    diag('usage');h('4989e5 49837d0006');j('0f82','reject');h('49837d0007');j('0f87','reject')
    h('4881ec00600000 4989e4 fc')
    for fd in range(3):
        h('bf'+imm(fd)+' be01000000 31d2');syscall(72);h('4885c0');neg('reject')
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
    # Bounded ASCII generation: at most 128 bytes, optional plus, ASCII whitespace,
    # single underscores between decimal digits. Normalize to canonical digit bytes
    # independently of on-disk JSON (which must remain exact). 1..2^63-1.
    diag('identity')
    h('498b7518 4889f7 b981000000 31c0 fc f2ae');nz('reject')
    rdi_ptr(GENBUF);h('4889f8');save(GEN)
    L('gen.leading');h('0fb60e 83f920');z('gen.leading.next')
    h('83f909');j('0f82','gen.sign');h('83f90d');j('0f87','gen.sign')
    L('gen.leading.next');h('48ffc6');j('e9','gen.leading')
    L('gen.sign');h('83f92b');nz('gen.init');h('48ffc6')
    L('gen.init');h('31c0 31d2')
    L('gen.digit');h('0fb60e 83e930 83f909');j('0f87','reject')
    h('486bc00a');j('0f80','reject');h('4801c8');j('0f80','reject')
    h('4885c0');z('gen.after');h('83c130 880c17 48ffc2')
    L('gen.after');h('48ffc6 0fb60e 83f95f');nz('gen.cont');h('48ffc6');j('e9','gen.digit')
    L('gen.cont');h('83f930');j('0f82','gen.trailing');h('83f939');j('0f86','gen.digit')
    L('gen.trailing');h('85c9');z('gen.end');h('83f920');z('gen.trailing.next')
    h('83f909');j('0f82','reject');h('83f90d');j('0f87','reject')
    L('gen.trailing.next');h('48ffc6 0fb60e');j('e9','gen.trailing')
    L('gen.end');h('4885c0');z('reject');h('4889d0');save(GENLEN)
    h('498b7520 4889f0');save(NAME);call('name');h('807e2a00');nz('reject')
    # Parent may be relative to original cwd; same openat2 no-symlink/magiclink walk,
    # owner-only directory check, lock and canonical getcwd.
    diag('parent');h('498b7510 bf9cffffff');j('488d15','root.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(ROOT);dircheck(ROOT)
    # Never enter a blocking flock. Check absolute budget before and after acquisition,
    # retry EAGAIN with a bounded sleep, EINTR with a fresh remaining-time sample.
    L('lock.try');call('remaining');h('4885c0');neg('reject');z('lock.expired')
    edi(ROOT);h('be05000000');syscall(73);h('4885c0');z('lock.acquired')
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
    edi(ROOT);syscall(81);check0();rdi_ptr(PPATH);h('be00100000');syscall(79);h('4885c0');neg('reject');h('48ffc8');save(PLEN)
    diag('state')
    # Canonical state inode, exact 0600/uid/one link, bounded read (no FIFO blocking).
    precheck(ROOT,'state.path',0o100600)
    edi(ROOT);j('488d35','state.path');j('488d15','read.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
    fstat(FD);same_inode();mode(0o100600);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
    get(STAT+48);h('4885c0');z('reject');h('483d00020000');j('0f87','reject');save(SIZE)
    call('read.exact.state');close(FD)
    ptr(STATE);get(SIZE);h('4801f0');save(STATEEND)
    # {"current":" + exact name + ","generation": + exact canonical digits + ,"previous":
    compare_const('state.prefix',len(b'{"current":"'))
    h('498bb424'+imm(NAME));rdi_ptr(STATE+len(b'{"current":"'));h('b92a000000 f3a6');nz('reject');h('4889fe')
    compare_const('state.middle',len(b'","generation":'))
    h('498bbc24'+imm(GEN));h('498b8c24'+imm(GENLEN)+' f3a6');nz('reject')
    compare_const('state.previous',len(b',"previous":'))
    h('803e6e');nz('previous.name');compare_const('null',4);j('e9','state.end')
    L('previous.name');h('803e22');nz('reject');h('48ffc6');call('name')
    # previous differs from current; generation 1 cannot have previous.
    h('56 498bbc24'+imm(NAME)+' b92a000000 f3a6');z('reject');h('5e 4883c62a')
    h('807e0022');nz('reject');h('48ffc6')
    get(GENLEN);h('4883f801');nz('state.end');h('498bbc24'+imm(GEN)+' 803f31');z('reject')
    L('state.end');compare_const('state.suffix',2);h('493bb424'+imm(STATEEND));nz('reject')
    diag('argument')
    # Select allowed target. Fixed argv pointers; local package version becomes relative path.
    for idx,name in enumerate(('store-check','store-commit','store-get','store-recover','store-snapshot','local-exchange')):
        cmp_arg(4,'selector'+str(idx),len(name)+1,'next'+str(idx))
        store_addr(SELECT,'selector'+str(idx));j('e9','local' if idx==5 else 'storage')
        L('next'+str(idx))
    j('e9','reject')
    L('storage');h('49837d0006');nz('reject')
    h('498b7530 803e2f');nz('reject');h('bf9cffffff');j('488d15','root.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
    edi(FD);syscall(81);check0();rdi_ptr(DPATH);h('be00100000');syscall(79);h('4885c0');neg('reject');h('48ffc8');save(DLEN);close(FD)
    # Compare canonical paths to min length; reject equality or slash boundary of ancestor.
    get(PLEN);h('493b8424'+imm(DLEN));j('0f86','parent.short')
    get(DLEN);h('4889c1');ptr(DPATH);rdi_ptr(PPATH);h('f3a6');nz('storage.ok');h('803f2f');z('reject');j('e9','storage.ok')
    L('parent.short');h('4889c1');ptr(PPATH);rdi_ptr(DPATH);h('f3a6');nz('storage.ok');h('803f00');z('reject');h('803f2f');z('reject')
    L('storage.ok');get(PLEN);h('4883f801');z('reject');get(DLEN);h('4883f801');z('reject');ptr(DPATH);h('4889f0');save(ARG);set64zero(MODE);j('e9','selected')
    L('local');cmp_arg(5,'v0',4,'local.v1');store_addr(ARG,'pkg0');j('e9','local.mode')
    L('local.v1');cmp_arg(5,'v1',4,'reject');store_addr(ARG,'pkg1')
    L('local.mode');set64zero(MODE);h('49837d0006');z('selected')
    for i,m in enumerate(('a','b','f')):
        cmp_arg(6,'mode'+str(i),2,'mode.next'+str(i));store_addr(MODE,'mode'+str(i));j('e9','selected');L('mode.next'+str(i))
    j('e9','reject')
    L('selected');diag('stage')
    # Open active stage relative to locked parent, require exact count 2. Known children then opened.
    edi(ROOT);rsi(NAME);j('488d15','dir.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(STAGE);dircheck(STAGE)
    edi(STAGE);h('ba02000000');call('dir.count')
    open_dir(STAGE,'tools');save(TOOLS);dircheck(TOOLS);edi(TOOLS);h('ba02000000');call('dir.count')
    # Verify profile child is present and directory. R23-B independently checks its entire contents.
    open_dir(STAGE,'profile');save(FD);close(FD)
    # Snapshot both checked native tool bytes into six-sealed memfds.
    for label,blob,off in (('verifier',verifier,VFD),('launcher',launcher,LFD)):
        precheck(TOOLS,label+'.path',0o100755)
        edi(TOOLS);j('488d35',label+'.path');j('488d15','read.how');h('41ba18000000');syscall(437);h('4885c0');neg('reject');save(FD)
        fstat(FD);same_inode();mode(0o100755);owner();h('4983bc24'+imm(STAT+16)+'01');nz('reject')
        h('4981bc24'+imm(STAT+48)+imm(len(blob)));nz('reject')
        set32(SIZE,len(blob));j('488d05',label+'.bytes');save(REF);call('snapshot');save(off)
    close(TOOLS);edi(STAGE);syscall(81);check0()
    diag('verify')
    # Child argv verifier, relative profile, NULL; empty env.
    store_addr(ARGV,'verifier.path');store_addr(ARGV+8,'profile');set64zero(ARGV+16)
    get(VFD);save(EXECFD);call('child');h('85c0');nz('reject');close(VFD)
    # test-only stop after whole profile verified and both snapshots sealed
    if probe:
        syscall(39);h('89c7 be13000000');syscall(62);check0()
    diag('launch');store_addr(ARGV,'launcher.path');store_addr(ARGV+8,'profile')
    get(SELECT);save(ARGV+16);get(ARG);save(ARGV+24);get(MODE);save(ARGV+32);set64zero(ARGV+40)
    get(LFD);save(EXECFD);call('child');h('89c7');j('e9','exit')
    L('reject');call('diagnostic');h('bf7d000000');L('exit');syscall(60);h('0f0b')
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
    # Read staged tool; exact byte compare to build-time pinned embedded bytes, then seal embedded bytes and read back.
    L('snapshot');call('read.exact');close(FD);ptr(BUF);h('498bbc24'+imm(REF)+' 498b8c24'+imm(SIZE)+' fc f3a6');nz('reject')
    j('488d3d','mem.name');h('be13000000');syscall(319);h('4885c0');neg('reject');save(FD)
    rsi(REF);h('4989f0');get(SIZE);h('4989c1')
    L('write.loop');h('4d85c9');z('written');edi(FD);h('4c89c6 4c89ca');syscall(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','write.loop')
    L('written');edi(FD);h('be40010000');syscall(91);check0()
    edi(FD);h('be09040000 ba3f000000');syscall(72);check0()
    edi(FD);h('be0a040000 31d2');syscall(72);h('4883f83f');nz('reject')
    fstat(FD);mode(0o100500);get(SIZE);h('493b8424'+imm(STAT+48));nz('reject')
    edi(FD);h('31f6 31d2');syscall(8);check0();call('read.exact')
    ptr(BUF);h('498bbc24'+imm(REF)+' 498b8c24'+imm(SIZE)+' fc f3a6');nz('reject');get(FD);h('c3')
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
    L('child.expired');j('488d05','diag.launch');h('4939c6');nz('child.verify.expired')
    diag('timeout');call('diagnostic');h('bf7e000000');j('e9','exit')
    L('child.verify.expired');diag('verify.timeout');j('e9','reject')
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
    h('bf26000000 be01000000 31d2 4531d2 4531c0');syscall(157);check0()
    call('remaining');h('4885c0');j('0f8e','reject') # silent pre-exec expiry/clock failure
    edi(EXECFD);j('488d35','empty');h('498d9424'+imm(ARGV));j('4c8d15','env');h('41b800100000');syscall(322);j('e9','reject')
    for label,data in {
        'root.how':struct.pack('<QQQ',0x90000,0,6),'dir.how':struct.pack('<QQQ',0x90000,0,15),
        'read.how':struct.pack('<QQQ',0x80800,0,15),'state.path':b'.pz-active\0',
        'state.prefix':b'{"current":"','state.middle':b'","generation":','state.previous':b',"previous":',
        'null':b'null','state.suffix':b'}\n','stage.prefix':b'.pz-stage-','tools':b'tools\0','profile':b'profile\0',
        'v0':b'1.0\0','v1':b'1.1\0','pkg0':b'profile/lib/network-sdk-v1.0.bin\0','pkg1':b'profile/lib/network-sdk-v1.1.bin\0',
        'verifier.path':b'verify-profile\0','launcher.path':b'launch-static\0','mem.name':b'pz-active-tool\0','empty':b'\0','env':bytes(8),
        'verifier.bytes':verifier,'launcher.bytes':launcher,
        'sigpipe.mask':struct.pack('<Q',1<<12),
        **{'diag.'+k:v for k,v in diagnostics.items()},
        **({'mark.pre':b'P','mark.armed':b'A'} if lifecycle_probe else {}),
        **{'selector'+str(i):n.encode()+b'\0' for i,n in enumerate(('store-check','store-commit','store-get','store-recover','store-snapshot','local-exchange'))},
        **{'mode'+str(i):m.encode()+b'\0' for i,m in enumerate(('a','b','f'))}
    }.items():L(label);a.b.extend(data)
    return elf(a.finish())
if __name__=='__main__':
    p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'launch-active'
    b=layout('--probe' in sys.argv[2:],'--lifecycle-probe' in sys.argv[2:],'--wait-probe' in sys.argv[2:]);p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
