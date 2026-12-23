"""Direct bytes: authoritative independent lab anchor and derived cache."""
import pathlib,sys,struct,hashlib,importlib.util
R=pathlib.Path(__file__).resolve().parent
I=R.parent/'r22i';H=R.parent/'r22h'
sys.path.insert(0,str(I))
from sha import sha256,Image,imm
spec=importlib.util.spec_from_file_location('r22i_layout',I/'layout.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
SIZE=6335;MAP=8192;RECORD=6567
V0=(H/'network-sdk.bin').read_bytes();assert len(V0)==SIZE and hashlib.sha256(V0).digest()==prior.PIN
V1=V0[:12]+b'\x01\x00\x00\x00'+V0[16:]
PIN0=hashlib.sha256(V0).digest();PIN1=hashlib.sha256(V1).digest()
def resolver():
    raw=(H/'resolver.bin').read_bytes();assert raw.count(V0[:160])==1
    raw1=raw.replace(V0[:160],V1[:160])
    a=Image();h,L,j=a.h,a.label,a.rel
    h('4885ff');j('0f84','bad');h('4881fe'+imm(SIZE));j('0f85','bad')
    h('4889f8 4801f0');j('0f82','bad')
    h('837f0c00');j('0f84','v0');h('837f0c01');j('0f84','v1')
    L('bad');h('31c0 c3')
    L('v0');a.b.extend(raw)
    L('v1');a.b.extend(raw1)
    return a.finish()

def record_verifier():
    # SysV (record RDI, len RSI, verify callback RDX). Result zero only on approval.
    # Independent transition key; bound new minor selects exact R22-L approved release.
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    h('53 4154 4155 4889fb 4989d4')
    h('4881fe'+imm(RECORD));nz('reject')
    h('4885db');z('reject');h('4d85e4');z('reject')
    h('48b8'+b'PZTRN001'.hex()+' 483903');nz('reject')
    h('488b4308 4883f801');j('0f82','reject');nz('next')
    h('837b10ff');nz('reject');h('837b1400');nz('reject');j('e9','target')
    L('next');h('8b4310 83f801');j('0f87','reject');h('83f001 3b4314');nz('reject')
    L('target');h('8b4314 3b8380000000');nz('reject')
    # signature=record+24, message=record, length=24, key pointer RIP-relative.
    h('488d7b18 4889de ba18000000');j('488d0d','key');h('41ffd4 85c0');nz('reject')
    # Authenticate complete nested release after ticket approval.
    h('488d7b58 be4f190000 4c89e2');j('e8','release');j('e9','done')
    L('reject');h('b801000000')
    L('done');h('415d 415c 5b c3')
    L('key');a.b.extend(bytes.fromhex('76d38d1f01648d006d74949a6b6d6549b4cb04ba77cc9caf96a132b0ced9156e'))
    L('release');a.b.extend((R.parent/'r22l/verify.bin').read_bytes())
    return a.finish()

def loader(probe=False,signed=False,execute=False):
    n=RECORD if signed else SIZE
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # load_at(rootfd EDI, component RSI). O_PATH before readable open.
    h('53 4154 4155 4156 4157 4881ec00020000 bbffffffff 41bfffffffff 4531e4')
    h('89bc24e0000000 4889b424e8000000 48899424f0000000');call('root');h('85c0');z('fail')
    h('488bb424e8000000');call('name');h('85c0');z('fail')
    # open_how at +0x100: O_PATH|O_CLOEXEC, mode=0, all four resolve restrictions.
    h('48c784240001000000002800 48c784240801000000000000 48c78424100100000f000000')
    h('b8b5010000 8bbc24e0000000 488bb424e8000000 488d942400010000 41ba18000000 0f05 4885c0');j('0f88','fail')
    h('4189c7 b805000000 4489ff 4889e6 0f05 4885c0');nz('fail')
    h('4889e6');call('trust');h('85c0');z('fail')
    if probe:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('fail')
    # Construct /proc/self/fd/N backwards; N is nonnegative kernel fd.
    h('488dbc24ff010000 c60700 4489f8 b90a000000')
    L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal')
    h('4883ef0e 4989fd');j('488d35','proc');h('b90e000000 fc f3a4')
    h('b801010000 bf9cffffff 4c89ee ba00080800 4531d2 0f05 4885c0');j('0f88','fail')
    h('89c3 b805000000 89df 488db42400010000 0f05 4885c0');nz('fail')
    h('488db42400010000');call('trust');h('85c0');z('fail')
    h('488b0424 483b842400010000');nz('fail')
    h('488b442408 483b842408010000');nz('fail')
    h('b803000000 4489ff 0f05 41bfffffffff 4885c0');nz('fail')
    h('b809000000 31ff be00200000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88','fail')
    h('4989c4 4989c5 41be'+imm(n))
    L('read');h('31c0 89df 4c89ee 4c89f2 0f05 4883f8fc');z('read')
    h('4885c0');j('0f8e','fail');h('4901c5 4929c6');nz('read')
    L('eof');h('31c0 89df 488db42490000000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('fail')
    # Linux close once (not retried on EINTR).
    h('b803000000 89df 0f05 bbffffffff 4885c0');nz('fail')
    if signed:
        # Call exact R22-L verifier on the private complete envelope.
        h('4c89e7 be'+imm(n)+' 488b9424f0000000');call('record.verify');h('85c0');nz('fail')
        # Seal authenticated envelope; return base for lifecycle, RX for consumer.
        h('b80a000000 4c89e7 be00200000 ba'+imm(5 if execute else 1)+' 0f05 4885c0');nz('fail')
        h('4c89e0');j('e9','ret')
    else:
        h('4c89e7 be'+imm(SIZE)+' 488d9424a0000000');call('sha');h('85c0');nz('fail')
        j('488d35','pin0');h('488dbc24a0000000 b920000000 fc f3a6');z('pin.ok')
        j('488d35','pin1');h('488dbc24a0000000 b920000000 fc f3a6');nz('fail')
        L('pin.ok')
        # Exact structural lookup before executable permission; no call into loaded package.
        h('4c89e7 be'+imm(SIZE)+' ba01000000 b901000000');call('resolve');h('4885c0');z('fail')
        h('b80a000000 4c89e7 be00200000 ba05000000 0f05 4885c0');nz('fail')
        h('4c89e0');j('e9','ret')
    L('fail');h('4585ff');j('0f88','close.read');h('b803000000 4489ff 0f05');L('close.read');h('85db');j('0f88','unmap')
    h('b803000000 89df 0f05')
    L('unmap');h('4d85e4');z('zero')
    h('b80b000000 4c89e7 be00200000 0f05')
    L('zero');h('31c0')
    L('ret');h('4881c400020000 415f 415e 415d 415c 5b c3')
    L('null');h('31c0 c3')
    # root(fd) -> 1 only for directory owned by euid and exact 0700.
    L('root');h('4881ec98000000 4889e6 b805000000 0f05 4885c0');nz('root.bad')
    h('817c2418c0410000');nz('root.bad')
    h('b86b000000 0f05 3b44241c');nz('root.bad')
    h('b801000000');j('e9','root.ret')
    L('root.bad');h('31c0')
    L('root.ret');h('4881c498000000 c3')
    # trust(stat RSI) -> 1 only for single-link exact private regular package.
    L('trust');h('48837e1001');nz('trust.bad')
    h('48817e30'+imm(n));nz('trust.bad')
    h('8b4618 3d80810000');z('trust.mode');h('3d00810000');nz('trust.bad')
    L('trust.mode');h('b86b000000 0f05 3b461c');nz('trust.bad')
    h('b801000000 c3')
    L('trust.bad');h('31c0 c3')
    # Validate bounded ASCII component. Reject . and ..; no slash possible.
    L('name');h('4885f6');z('name.bad');h('31c9')
    L('name.loop');h('0fb6040e 84c0');z('name.end')
    h('83f940');j('0f83','name.bad')
    for ch in (46,45,95):
        h('3c'+format(ch,'02x'));z('name.next')
    h('3c30');j('0f82','name.bad');h('3c39');j('0f86','name.next')
    h('3c41');j('0f82','name.bad');h('3c5a');j('0f86','name.next')
    h('3c61');j('0f82','name.bad');h('3c7a');j('0f87','name.bad')
    L('name.next');h('ffc1');j('e9','name.loop')
    L('name.end');h('85c9');z('name.bad');h('83f902');j('0f87','name.ok')
    h('803e2e');nz('name.ok');h('83f901');z('name.bad');h('807e012e');z('name.bad')
    L('name.ok');h('b801000000 c3')
    L('name.bad');h('31c0 c3')
    L('proc');a.b.extend(b'/proc/self/fd/')
    if signed:
        L('record.verify');a.b.extend(record_verifier())
    else:
        L('pin0');a.b.extend(PIN0);L('pin1');a.b.extend(PIN1)
        L('sha');a.b.extend(sha256())
        L('resolve');a.b.extend(resolver())
    return a.finish()
def elf(a):
    # Hand-packed ELF dynamic imports, same ABI as R22-L. RX and RW separate.
    base=0x400000
    header_size=64+7*56
    names=b'\0libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0'
    L=a.label
    L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
    L('str');a.b.extend(names)
    L('sym');a.b.extend(bytes(24))
    for name in (b'sodium_init',b'crypto_sign_verify_detached'):
        a.b.extend(struct.pack('<IBBHQQ',names.index(name),18,0,0,0,0))
    L('hash');a.b.extend(struct.pack('<6I',1,3,1,0,2,0))
    L('rela')
    # Compute next page after RO relocations.
    rw=(len(a.b)+48+4095)&~4095
    for i in (1,2):a.b.extend(struct.pack('<QQq',base+rw+8*(i-1),(i<<32)|6,0))
    a.b.extend(bytes(rw-len(a.b)))
    L('init');a.b.extend(bytes(8))
    L('verify');a.b.extend(bytes(8))
    L('dyn')
    at=lambda n:base+a.labels[n]
    for tag,val in [(1,1),(4,at('hash')),(5,at('str')),(6,at('sym')),(10,len(names)),(11,24),(7,at('rela')),(8,48),(9,24),(0,0)]:
        a.b.extend(struct.pack('<QQ',tag,val))
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,at('entry'),64,0,0,64,56,7,0,0,0)
    for t,f,o,n,align in [(6,4,64,392,8),(3,4,a.labels['interp'],28,1),(1,5,0,rw,4096),(1,6,rw,176,4096),(2,6,rw+16,160,8),(0x6474e552,4,rw,176,1),(0x6474e551,6,0,0,16)]:
        header+=struct.pack('<IIQQQQQQ',t,f,o,base+o,base+o,n,n,align)
    assert len(header)==header_size
    a.b[:header_size]=header
    return a.finish()
def fd_helpers(a):
    h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    # parse decimal FD string RDI => EAX, -1 on malformed or out of range.
    L('parse.fd');h('31c9 4531c0')
    L('pf.loop');h('0fb607 84c0');z('pf.end')
    h('83e830 83f809');j('0f87','pf.bad')
    h('4d6bc00a 4901c0 4981f8ffffff7f');j('0f87','pf.bad')
    h('ffc1 83f90a');j('0f87','pf.bad');h('48ffc7');j('e9','pf.loop')
    L('pf.end');h('85c9');z('pf.bad');h('4183f803');j('0f82','pf.bad');h('4489c0 c3')
    L('pf.bad');h('b8ffffffff c3')
    # distinct private roots: fstat both, euid/mode exact, dev+ino unequal.
    L('distinct');h('4881ec30010000 89b42420010000 b805000000 4889e6 0f05 4885c0');nz('df.bad')
    h('b805000000 8bbc2420010000 488db42490000000 0f05 4885c0');nz('df.bad')
    h('817c2418c0410000');nz('df.bad');h('81bc24a8000000c0410000');nz('df.bad')
    h('b86b000000 0f05 3b44241c');nz('df.bad');h('3b8424ac000000');nz('df.bad')
    h('488b0424 483b842490000000');nz('df.good')
    h('488b442408 483b842498000000');z('df.bad')
    L('df.good');h('31c0');j('e9','df.ret')
    L('df.bad');h('b801000000')
    L('df.ret');h('4881c430010000 c3')

def lifecycle(probe=0):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    a.b.extend(bytes(64+7*56));L('entry')
    j('ff15','init');h('85c0');j('0f88','bad.io')
    # argc=4: directory, i/u/r, source. Source snapshot before fchdir.
    h('4889e3 48833b05');nz('bad.args')
    h('488b4320 80780100');nz('bad.args')
    h('0fb628 83fd69');z('args.ok');h('83fd75');z('args.ok');h('83fd72');z('args.ok');h('83fd63');nz('bad.args')
    L('args.ok')
    # Parse inherited root fd decimal, <= INT_MAX, >=3.
    h('488b7b10 4531ed 31c9')
    L('digit');h('0fb607 84c0');z('digits.end')
    h('83e830 83f809');j('0f87','bad.args')
    h('4d6bed0a 4901c5 4981fdffffff7f');j('0f87','bad.args')
    h('ffc1 83f90a');j('0f87','bad.args');h('48ffc7');j('e9','digit')
    L('digits.end');h('85c9');z('bad.args');h('4183fd03');j('0f82','bad.args')
    # Independent open description for flock even if callers share inherited fd.
    j('488d35','dot');h('b801010000 4489ef ba00000900 4531d2 0f05 4885c0');j('0f88','bad.policy')
    h('4989c5 4881ec00010000 b805000000 4489ef 4889e6 0f05 4885c0');nz('bad.policy')
    h('817c2418c0410000');nz('bad.policy')
    h('b86b000000 0f05 3b44241c');nz('bad.policy')
    h('b849000000 4489ef be06000000 0f05 4885c0');nz('bad.io')
    h('488b7b18');call('parse.fd');h('85c0');j('0f88','bad.args')
    h('89c7');j('488d35','dot');h('b801010000 ba00000900 4531d2 0f05 4885c0');j('0f88','bad.policy')
    h('898424e0000000 4489ef 89c6');call('distinct');h('85c0');nz('bad.policy')
    h('c78424e800000000000000 83fd63');nz('normal')
    # Recovery source argument must be "-", load authoritative committed anchor.
    h('488b4328 6681382d00');nz('bad.args')
    j('488d35','active');h('4489ef');j('488b15','verify');call('signed.loader');h('4885c0');z('bad.policy');h('4989c4')
    h('b84a000000 4489ef 0f05 4885c0');nz('committed');j('e9','mirror')
    L('normal')
    # Deny reserved source names with exact NUL-terminated comparisons.
    h('488b7328');j('488d3d','active');call('equal');h('85c0');nz('bad.policy')
    h('488b7328');j('488d3d','stage');call('equal');h('85c0');nz('bad.policy')
    h('8bbc24e0000000 488b7328');j('488b15','verify');call('signed.loader');h('4885c0');z('bad.policy');h('4989c4')
    h('418b8424f4000000 83fd75');z('candidate.update')
    h('85c0');nz('bad.policy');j('e9','dir')
    L('candidate.update');h('83f801');nz('bad.policy')
    L('dir')
    # stat current with AT_SYMLINK_NOFOLLOW, reject any existing entry for install.
    j('488d35','active')
    h('b806010000 4489ef 4889e2 41ba00010000 0f05 83fd69');nz('existing')
    h('4883f8fe');nz('bad.policy');h('49837c240801');nz('bad.policy');j('e9','stage.prepare')
    L('existing');h('4885c0');nz('bad.policy')
    j('488d35','active');h('4489ef');j('488b15','verify');call('signed.loader');h('4885c0');z('bad.policy')
    h('488b5008 4883c201');j('0f82','bad.policy');h('4939542408');nz('bad.policy')
    h('8b80f4000000 413b442410');nz('bad.policy');h('83fd75');nz('rollback.check')
    h('85c0');nz('bad.policy');j('e9','stage.prepare')
    L('rollback.check');h('83f801');nz('bad.policy')
    # Under cooperative lock, remove stale reserved stage; ENOENT fine.
    L('stage.prepare');j('488d35','stage');h('b807010000 4489ef 31d2 0f05 4885c0');z('stage.open')
    h('4883f8fe');nz('stage.error')
    L('stage.open');j('488d35','stage')
    # openat(dirfd,stage,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600)
    h('b801010000 4489ef bac1000a00 41ba80010000 0f05 4885c0');j('0f88','stage.error')
    h('4989c6 4d89e7 b9'+imm(RECORD)+' 48890c24') # remaining memory stable across syscall RCX clobber
    L('write');h('b801000000 4489f7 4c89fe 488b1424 0f05 4883f8fc');z('write')
    h('4885c0');j('0f8e','stage.fail');h('4901c7 48290424');nz('write')
    h('b84a000000 4489f7 0f05 4885c0');nz('stage.fail')
    h('b803000000 4489f7 0f05 4885c0');nz('stage.closed.fail')
    if probe in (1,4):
        h('83bc24e8000000'+('00' if probe==1 else '01'));nz('skip.before');h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('stage.closed.fail');L('skip.before')
    # Re-open staged file, verify pinned snapshot and intended minor again.
    # No adversarial writer is allowed between this check and rename.
    j('488d35','stage');h('4489ef');j('488b15','verify');call('signed.loader');h('4885c0');z('stage.closed.fail')
    h('4989c7 4c89e6 4c89ff b9'+imm(RECORD)+' fc f3a6 0f94c0 0fb6c0 89442408')
    h('b80b000000 4c89ff be00200000 0f05 4885c0');nz('stage.closed.fail')
    h('837c240801');nz('stage.closed.fail')
    # renameat2(dirfd,stage,dirfd,active, flags) atomic. Install NOREPLACE.
    j('488d35','stage');j('4c8d15','active')
    h('b83c010000 4489ef 4489ea 4531c0 83fd69');nz('rename')
    h('41b801000000')
    L('rename');h('0f05 4885c0');nz('stage.closed.fail')
    if probe in (2,5):
        h('83bc24e8000000'+('00' if probe==2 else '01'));nz('skip.after');h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('committed');L('skip.after')
    h('b84a000000 4489ef 0f05 4885c0');nz('committed')
    h('83bc24e800000001');z('complete')
    if probe==3:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('committed')
    L('mirror');h('c78424e800000001000000 448bac24e0000000 31ed');j('e9','stage.prepare')
    L('complete');h('31ff');j('e9','exit')
    L('stage.fail');h('b803000000 4489f7 0f05')
    L('stage.closed.fail');j('488d35','stage');h('b807010000 4489ef 31d2 0f05')
    L('stage.error');h('83bc24e800000001');z('committed')
    L('bad.io');h('bf02000000');j('e9','exit')
    L('bad.args');h('bf01000000');j('e9','exit')
    L('bad.policy');h('bf03000000');j('e9','exit')
    L('committed');h('bf04000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('equal');h('0fb607 3a06');nz('equal.no');h('84c0');z('equal.yes');h('48ffc7 48ffc6');j('e9','equal')
    L('equal.yes');h('b801000000 c3')
    L('equal.no');h('31c0 c3')
    L('dot');a.b.extend(b'.\0')
    L('active');a.b.extend(b'active.pkg\0')
    L('stage');a.b.extend(b'stage.pkg\0')
    L('signed.loader');a.b.extend(loader(signed=True))
    fd_helpers(a)
    return elf(a)

def consumer_loader(a,probe=False):
    h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    L('loader');h('53 4154 4155 4889fb 4989f4');j('ff15','init');h('85c0');j('0f88','cl.bad')
    h('4889df');j('e8','parse.fd');h('85c0');j('0f88','cl.bad');h('89c3')
    h('4c89e7');j('e8','parse.fd');h('85c0');j('0f88','cl.bad');h('4189c5')
    h('89df 4489ee');j('e8','distinct');h('85c0');nz('cl.bad')
    h('89df');j('488d35','cl.active');j('488b15','verify');j('e8','cl.signed')
    h('4885c0');z('cl.bad');h('4989c4')
    h('4489ef');j('488d35','cl.active');j('488b15','verify');j('e8','cl.signed')
    h('4885c0');z('cl.bad');h('4889c7 4c89e6 b9'+imm(RECORD)+' fc f3a6');nz('cl.bad')
    if probe:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('cl.bad')
    h('498d8424e8000000 415d 415c 5b c3')
    L('cl.bad');h('31c0 415d 415c 5b c3')
    L('cl.active');a.b.extend(b'active.pkg\0')
    L('cl.signed');a.b.extend(loader(signed=True,execute=True))
    fd_helpers(a)

def ping(resolve,probe=False):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    a.b.extend(bytes(64+7*56));L('entry')
    body=b'PZ-PING-1'
    # argv package, fd decimal 3..INT_MAX. Original stack RBX, FD EBP.
    h('4889e3 48833b04');nz('bad.args')
    h('488b7b20 31ed 31c9')
    L('digit');h('0fb607 84c0');z('digits.end')
    h('83e830 83f809');j('0f87','bad.args')
    h('486bed0a 4801c5 4881fdffffff7f');j('0f87','bad.args')
    h('ffc1 83f90a');j('0f87','bad.args');h('48ffc7');j('e9','digit')
    L('digits.end');h('85c9');z('bad.args');h('83fd03');j('0f82','bad.args')
    h('4881ec00010000 4989e4 488b7b10 488b7318');call('loader');h('4885c0');z('bad.pkg');h('4989c5')
    for eid,offset in ((1,0x80),(4,0x88),(5,0x90)):
        h('4c89ef be'+imm(SIZE)+' ba'+imm(eid)+' b901000000');call('resolve');h('4885c0');z('bad.pkg')
        h('49898424'+imm(offset))
    h('4889df 31f6 41ff942480000000 4885c0');z('bad.net');h('4989c6')
    h('4c89e7 4c89f6 89ea');j('488d0d','body')
    h('41b8'+imm(len(body))+' 41ff942488000000 85c0');nz('bad.net')
    L('round');h('418b442420 83f805');z('complete');j('0f87','bad.net')
    h('4189ac24a0000000 b904000000 83f803');j('0f82','events');h('b901000000')
    L('events');h('41898c24a4000000 b807000000 498dbc24a0000000 be01000000 ba0a000000 0f05 4883f8fc');z('round')
    h('4885c0');j('0f88','bad.net')
    h('4c89e7 4c89f6 410fb79424a6000000 41ff942490000000');j('e9','round')
    L('complete');h('b803000000 89ef 0f05 4885c0');nz('bad.net')
    # stdout exact 12 bytes: u32 package minor + u64 FNV receipt.
    h('418b450c 41898424b0000000 498b442430 49898424b4000000 498db424b0000000 ba0c000000')
    L('out');h('b801000000 bf01000000 0f05 4883f8fc');z('out')
    h('4885c0');j('0f8e','bad.net');h('4801c6 4829c2');nz('out')
    h('31ff');j('e9','exit')
    L('bad.args');h('bf01000000');j('e9','exit')
    L('bad.net');h('bf02000000');j('e9','exit')
    L('bad.pkg');h('bf03000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('body');a.b.extend(body)
    consumer_loader(a,probe)
    L('resolve');a.b.extend(resolve)
    return elf(a)

def exchange(resolve,probe=False):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    call=lambda t:j('e8',t)
    a.b.extend(bytes(64+7*56));L('entry')
    # Original stack in RBX, mode in EBP, stack frame R12.
    # argv: external package path, optional a/b/f.
    h('4889e3 31ed 48833b03');z('args.ok')
    h('48833b04');nz('bad.input')
    h('488b4320 80780100');nz('bad.input')
    h('803861');z('args.ok');h('803862');z('args.bound');h('803866');nz('bad.input')
    h('bd02000000');j('e9','args.ok')
    L('args.bound');h('bd01000000')
    L('args.ok');h('4881ec80010000 4989e4 488b7b10 488b7318')
    call('loader');h('4885c0');z('bad.catalog');h('4989842460010000')
    # Resolve five exports from authenticated external snapshot.
    for i in range(1,6):
        h('498bbc2460010000 be'+imm(SIZE)+' ba'+imm(i)+' b901000000')
        call('resolve');h('4885c0');z('bad.catalog')
        h('49898424'+imm(0x100+(i-1)*8))
    # Read exact framed payload and EOF before opening or adopting any socket.
    h('498dbc2438010000 be08000000');call('read.exact');h('85c0');nz('bad.input')
    h('4d8bbc2438010000 4981ff00001000');j('0f87','bad.input')
    h('b809000000 31ff be00002000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88','bad.runtime')
    h('4989c5 4c89ef 4c89fe');call('read.exact');h('85c0');nz('bad.input')
    L('source.eof');h('31c0 31ff 498db42458010000 ba01000000 0f05 4883f8fc');z('source.eof');h('4885c0');nz('bad.input')
    # Shared SDK boot and exclusive local Unix stream pair.
    h('4889df 89ee 41ff942400010000 4885c0');z('bad.runtime');h('4989c6')
    h('b835000000 bf01000000 be01000000 31d2 4d8d942430010000 0f05 4885c0');nz('bad.runtime')
    # Receiver init(state,SDK,fd,buffer,capacity)
    h('4c89e7 4c89f6 418b942430010000 498d8d00001000 41b800001000 41ff942408010000 85c0');nz('bad.runtime')
    # Client init(state,SDK,fd,body,len)
    h('498dbc2480000000 4c89f6 418b942434010000 4c89e9 4d89f8 41ff942418010000 85c0');nz('bad.runtime')
    L('round');h('418b442420 83f805');j('0f87','bad.runtime')
    h('418b9424a0000000 83fa05');j('0f87','bad.runtime')
    h('83f805');nz('server.active');h('83fa05');z('completed')
    h('41c7842440010000ffffffff 31c9');j('e9','server.events')
    L('server.active');h('418b8c2430010000 41898c2440010000 b901000000 83f803');j('0f82','server.events');h('b904000000')
    L('server.events');h('41898c2444010000 83fa05');nz('client.active')
    h('41c7842448010000ffffffff 31c9');j('e9','client.events')
    L('client.active');h('418b8c2434010000 41898c2448010000 b904000000 83fa03');j('0f82','client.events');h('b901000000')
    L('client.events');h('41898c244c010000')
    L('poll');h('b807000000 498dbc2440010000 be02000000 ba0a000000 0f05 4883f8fc');z('round')
    h('4885c0');j('0f88','bad.runtime')
    # Scan both independent states on every wake/timeout, even if not ready.
    h('4c89e7 4c89f6 410fb7942446010000 41ff942410010000')
    h('498dbc2480000000 4c89f6 410fb794244e010000 41ff942420010000')
    j('e9','round')
    L('completed')
    # Require both exact lengths/hashes and exact body equality (independent output oracle also checks).
    h('4d397c2428');nz('bad.runtime');h('4d39bc24a8000000');nz('bad.runtime')
    h('498b442430 493b8424b0000000');nz('bad.runtime')
    h('4c89ef 498db500001000 4c89f9 fc f3a6');nz('bad.runtime')
    # Close both sockets before local output; process exit owns mapping cleanup.
    for off in (0x130,0x134):
        h('b803000000 418bbc24'+imm(off)+' 0f05 4885c0');nz('bad.runtime')
    h('498d7c2428 be10000000');call('write.exact');h('85c0');nz('bad.input')
    h('498dbd00001000 4c89fe');call('write.exact');h('85c0');nz('bad.input')
    h('31ff');j('e9','exit')
    L('bad.input');h('bf01000000');j('e9','exit')
    L('bad.runtime');h('bf02000000');j('e9','exit')
    L('bad.catalog');h('bf03000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('read.exact');h('4889f2 4889fe 4885d2');z('read.ok')
    L('read.loop');h('31c0 31ff 0f05 4883f8fc');z('read.loop');h('4885c0');j('0f8e','io.bad')
    h('4801c6 4829c2');nz('read.loop')
    L('read.ok');h('31c0 c3')
    L('write.exact');h('4889f2 4889fe 4885d2');z('write.ok')
    L('write.loop');h('b801000000 bf01000000 0f05 4883f8fc');z('write.loop');h('4885c0');j('0f8e','io.bad')
    h('4801c6 4829c2');nz('write.loop')
    L('write.ok');h('31c0 c3')
    L('io.bad');h('b8ffffffff c3')
    consumer_loader(a,probe)
    L('resolve');a.b.extend(resolve)
    return elf(a)

if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
    res=resolver()
    artifacts=[('lifecycle',lifecycle()),('lifecycle-before',lifecycle(1)),('lifecycle-after',lifecycle(2)),('lifecycle-anchor-synced',lifecycle(3)),('lifecycle-cache-before',lifecycle(4)),('lifecycle-cache-after',lifecycle(5)),('exchange',exchange(res)),('exchange-snapshot',exchange(res,True)),('ping',ping(res))]
    for name,raw in artifacts:
        f=out/name;f.write_bytes(raw);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');f.chmod(0o755)
        print(name,len(raw),hashlib.sha256(raw).hexdigest())
