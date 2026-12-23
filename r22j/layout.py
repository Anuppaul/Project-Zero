"""Direct bytes: two-version pinned loader and isolated package lifecycle."""
import pathlib,sys,struct,hashlib,importlib.util
R=pathlib.Path(__file__).resolve().parent
I=R.parent/'r22i';H=R.parent/'r22h'
sys.path.insert(0,str(I))
from sha import sha256,Image,imm
spec=importlib.util.spec_from_file_location('r22i_layout',I/'layout.py')
prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
SIZE=6335;MAP=8192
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

def loader():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # load(path RDI) -> private RX mapping or NULL. Linux x86-64 stat layout.
    h('4885ff');z('null')
    h('53 4154 4155 4156 4157 4881ecd0000000 31db ffcb 4531e4')
    # openat(AT_FDCWD,path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW|O_NONBLOCK,0)
    h('4889fe bf9cffffff ba00080a00 4531d2 b801010000 0f05 4885c0');j('0f88','fail')
    h('89c3 b805000000 89df 4889e6 0f05 4885c0');nz('fail')
    # Regular file and exact size. mode at stat+24, size at stat+48.
    h('8b442418 2500f00000 3d00800000');nz('fail')
    h('48817c2430'+imm(SIZE));nz('fail')
    h('b809000000 31ff be00200000 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88','fail')
    h('4989c4 4989c5 41be'+imm(SIZE))
    L('read');h('31c0 89df 4c89ee 4c89f2 0f05 4883f8fc');z('read')
    h('4885c0');j('0f8e','fail');h('4901c5 4929c6');nz('read')
    L('eof');h('31c0 89df 488db42490000000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('fail')
    # Linux close once (not retried on EINTR).
    h('b803000000 89df 0f05 bbffffffff 4885c0');nz('fail')
    h('4c89e7 be'+imm(SIZE)+' 488d9424a0000000');call('sha');h('85c0');nz('fail')
    j('488d35','pin0');h('488dbc24a0000000 b920000000 fc f3a6');z('pin.ok')
    j('488d35','pin1');h('488dbc24a0000000 b920000000 fc f3a6');nz('fail')
    L('pin.ok')
    # Exact structural lookup before executable permission; no call into loaded package.
    h('4c89e7 be'+imm(SIZE)+' ba01000000 b901000000');call('resolve');h('4885c0');z('fail')
    h('b80a000000 4c89e7 be00200000 ba05000000 0f05 4885c0');nz('fail')
    h('4c89e0');j('e9','ret')
    L('fail');h('85db');j('0f88','unmap')
    h('b803000000 89df 0f05')
    L('unmap');h('4d85e4');z('zero')
    h('b80b000000 4c89e7 be00200000 0f05')
    L('zero');h('31c0')
    L('ret');h('4881c4d0000000 415f 415e 415d 415c 5b c3')
    L('null');h('31c0 c3')
    L('pin0');a.b.extend(PIN0);L('pin1');a.b.extend(PIN1)
    L('sha');a.b.extend(sha256())
    L('resolve');a.b.extend(resolver())
    return a.finish()
def elf(a):
    code=a.finish();size=176+len(code)
    header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
    return header+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def lifecycle(load,probe=0):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # argc=4: directory, i/u/r, source. Source snapshot before fchdir.
    h('4889e3 48833b04');nz('bad.args')
    h('488b4318 80780100');nz('bad.args')
    h('0fb628 83fd69');z('args.ok');h('83fd75');z('args.ok');h('83fd72');nz('bad.args')
    L('args.ok');h('488b7b20');call('loader');h('4885c0');z('bad.policy');h('4989c4')
    # candidate minor must match intended operation.
    h('418b44240c 83fd75');z('candidate.update')
    h('85c0');nz('bad.policy');j('e9','dir')
    L('candidate.update');h('83f801');nz('bad.policy')
    L('dir')
    # openat directory O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC (read only).
    h('488b7310 bf9cffffff ba00000b00 4531d2 b801010000 0f05 4885c0');j('0f88','bad.io')
    h('4989c5 b849000000 4489ef be06000000 0f05 4885c0');nz('bad.io') # flock LOCK_EX|LOCK_NB
    h('b851000000 4489ef 0f05 4885c0');nz('bad.io') # fchdir
    # stat current with AT_SYMLINK_NOFOLLOW, reject any existing entry for install.
    h('4881ec00010000');j('488d35','active')
    h('b806010000 4489ef 4889e2 41ba00010000 0f05 83fd69');nz('existing')
    h('4883f8fe');nz('bad.policy');j('e9','stage.prepare')
    L('existing');h('4885c0');nz('bad.policy')
    j('488d3d','active');call('loader');h('4885c0');z('bad.policy')
    h('8b400c 83fd75');nz('rollback.check')
    h('85c0');nz('bad.policy');j('e9','stage.prepare')
    L('rollback.check');h('83f801');nz('bad.policy')
    # Under cooperative lock, remove stale reserved stage; ENOENT fine.
    L('stage.prepare');j('488d3d','stage');h('b857000000 0f05 4885c0');z('stage.open')
    h('4883f8fe');nz('bad.io')
    L('stage.open');j('488d35','stage')
    # openat(dirfd,stage,O_WRONLY|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600)
    h('b801010000 4489ef bac1000a00 41ba80010000 0f05 4885c0');j('0f88','bad.io')
    h('4989c6 4d89e7 b9'+imm(SIZE)+' 48890c24') # remaining memory stable across syscall RCX clobber
    L('write');h('b801000000 4489f7 4c89fe 488b1424 0f05 4883f8fc');z('write')
    h('4885c0');j('0f8e','stage.fail');h('4901c7 48290424');nz('write')
    h('b84a000000 4489f7 0f05 4885c0');nz('stage.fail')
    h('b803000000 4489f7 0f05 4885c0');nz('stage.closed.fail')
    if probe==1:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('stage.closed.fail')
    # Re-open staged file, verify pinned snapshot and intended minor again.
    # No adversarial writer is allowed between this check and rename.
    j('488d3d','stage');call('loader');h('4885c0');z('stage.closed.fail')
    h('4989c7 8b400c 413b44240c 0f94c0 0fb6c0 89442408')
    h('b80b000000 4c89ff be00200000 0f05 4885c0');nz('stage.closed.fail')
    h('837c240801');nz('stage.closed.fail')
    # renameat2(dirfd,stage,dirfd,active, flags) atomic. Install NOREPLACE.
    j('488d35','stage');j('4c8d15','active')
    h('b83c010000 4489ef 4489ea 4531c0 83fd69');nz('rename')
    h('41b801000000')
    L('rename');h('0f05 4885c0');nz('stage.closed.fail')
    if probe==2:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('committed')
    h('b84a000000 4489ef 0f05 4885c0');nz('committed')
    h('31ff');j('e9','exit')
    L('stage.fail');h('b803000000 4489f7 0f05')
    L('stage.closed.fail');j('488d3d','stage');h('b857000000 0f05')
    L('bad.io');h('bf02000000');j('e9','exit')
    L('bad.args');h('bf01000000');j('e9','exit')
    L('bad.policy');h('bf03000000');j('e9','exit')
    L('committed');h('bf04000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('active');a.b.extend(b'active.pkg\0')
    L('stage');a.b.extend(b'stage.pkg\0')
    L('loader');a.b.extend(load)
    return elf(a)
def ping(load,resolve):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    body=b'PZ-PING-1'
    # argv package, fd decimal 3..INT_MAX. Original stack RBX, FD EBP.
    h('4889e3 48833b03');nz('bad.args')
    h('488b7b18 31ed 31c9')
    L('digit');h('0fb607 84c0');z('digits.end')
    h('83e830 83f809');j('0f87','bad.args')
    h('486bed0a 4801c5 4881fdffffff7f');j('0f87','bad.args')
    h('ffc1 83f90a');j('0f87','bad.args');h('48ffc7');j('e9','digit')
    L('digits.end');h('85c9');z('bad.args');h('83fd03');j('0f82','bad.args')
    h('4881ec00010000 4989e4 488b7b10');call('loader');h('4885c0');z('bad.pkg');h('4989c5')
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
    L('loader');a.b.extend(load)
    L('resolve');a.b.extend(resolve)
    return elf(a)
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
    load=loader();res=resolver()
    for name,raw in [('network-sdk-v1.1.bin',V1),('loader.bin',load),('resolver.bin',res),('exchange',prior.fixture(load,res)),('ping',ping(load,res)),('lifecycle',lifecycle(load)),('lifecycle-before',lifecycle(load,1)),('lifecycle-after',lifecycle(load,2))]:
        p=out/name;p.write_bytes(raw);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n')
        if not name.endswith('.bin'):p.chmod(0o755)
        print(name,len(raw),hashlib.sha256(raw).hexdigest())
