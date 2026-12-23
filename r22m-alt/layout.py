"""R22-M: literal machine bytes and ELF/rel32 layout only.
Confined loader prefix and lifecycle flow adapted from R22-K;
frozen R22-K package loader and R22-L verifier embedded without alteration.
"""
from pathlib import Path
import struct, hashlib, sys
R=Path(__file__).resolve().parent
SIZE=6335
RECORD=6479
pack=lambda fmt,*v:struct.pack('<'+fmt,*v)
imm=lambda n:pack('I',n).hex()
class Image:
    def __init__(self):
        self.b=bytearray()
        self.labels={}
        self.fix=[]
    def h(self,s):self.b.extend(bytes.fromhex(s))
    def label(self,name):self.labels[name]=len(self.b)
    def rel(self,s,name):
        self.h(s)
        self.fix.append((len(self.b),name))
        self.b.extend(bytes(4))
    def finish(self):
        for off,name in self.fix:
            self.b[off:off+4]=pack('i',self.labels[name]-off-4)
        return bytes(self.b)

def signed_loader(a,probe=False):
    h=a.h
    def L(t): a.label('signed.'+t)
    def j(op,t): a.rel(op,'signed.'+t)
    L('entry')
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # load_at(rootfd EDI, component RSI). O_PATH before readable open.
    h('53 4154 4155 4156 4157 4881ec00020000 bbffffffff 41bfffffffff 4531e4')
    h('89bc24e0000000 4889b424e8000000');call('root');h('85c0');z('fail')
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
    h('4989c4 4989c5 41be'+imm(RECORD))
    L('read');h('31c0 89df 4c89ee 4c89f2 0f05 4883f8fc');z('read')
    h('4885c0');j('0f8e','fail');h('4901c5 4929c6');nz('read')
    L('eof');h('31c0 89df 488db42490000000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('fail')
    # Linux close once (not retried on EINTR).
    h('b803000000 89df 0f05 bbffffffff 4885c0');nz('fail')
    # Seal entire exact snapshot read-only before authenticating.
    h('b80a000000 4c89e7 be00200000 ba01000000 0f05 4885c0');nz('fail')
    # R22-L callback ABI: verify(snapshot, 6479, trusted sodium callback).
    h('4c89e7 be'+imm(RECORD));a.rel('488b15','sodium.verify');a.rel('e8','verify.raw')
    h('85c0');nz('fail')
    # Return interior payload pointer; manager uses it directly, never reopens source.
    h('498d842490000000');j('e9','ret')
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
    h('48817e30'+imm(RECORD));nz('trust.bad')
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

def lifecycle(probe=0):
    a=Image();h,L,j=a.h,a.label,a.rel
    a.b.extend(bytes(64+7*56))
    L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
    L('start')
    j('ff15','sodium.init');h('85c0');j('0f88','bad.io')
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    # argc=4: inherited directory FD, i/u/r, signed source.
    h('4889e3 48833b04');nz('bad.args')
    h('488b4318 80780100');nz('bad.args')
    h('0fb628 83fd69');z('args.ok');h('83fd75');z('args.ok');h('83fd72');nz('bad.args')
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
    # Deny reserved source names with exact NUL-terminated comparisons.
    h('488b7320');j('488d3d','active');call('equal');h('85c0');nz('bad.policy')
    h('488b7320');j('488d3d','stage');call('equal');h('85c0');nz('bad.policy')
    h('4489ef 488b7320');call('signed.entry');h('4885c0');z('bad.policy');h('4989c4')
    # Diagnostic checkpoint after cryptographic approval, before operation testing/staging.
    if probe==3:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('bad.io')
    h('418b44240c 83fd75');z('candidate.update')
    h('85c0');nz('bad.policy');j('e9','dir')
    L('candidate.update');h('83f801');nz('bad.policy')
    L('dir')
    # stat current with AT_SYMLINK_NOFOLLOW, reject any existing entry for install.
    j('488d35','active')
    h('b806010000 4489ef 4889e2 41ba00010000 0f05 83fd69');nz('existing')
    h('4883f8fe');nz('bad.policy');j('e9','stage.prepare')
    L('existing');h('4885c0');nz('bad.policy')
    j('488d35','active');h('4489ef');call('loader');h('4885c0');z('bad.policy')
    h('8b400c 83fd75');nz('rollback.check')
    h('85c0');nz('bad.policy');j('e9','stage.prepare')
    L('rollback.check');h('83f801');nz('bad.policy')
    # Under cooperative lock, remove stale reserved stage; ENOENT fine.
    L('stage.prepare');j('488d35','stage');h('b807010000 4489ef 31d2 0f05 4885c0');z('stage.open')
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
    # Re-open staged file and verify pinned snapshot again.
    # No adversarial writer is allowed between this check and rename.
    j('488d35','stage');h('4489ef');call('loader');h('4885c0');z('stage.closed.fail')
    # Compare every staged byte to the authenticated payload, not just minor.
    h('4989c7 4889c7 4c89e6 b9'+imm(SIZE)+' fc f3a6 0f94c0 0fb6c0 89442408')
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
    L('stage.closed.fail');j('488d35','stage');h('b807010000 4489ef 31d2 0f05')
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
    L('loader');a.b.extend(frozen('r22k/loader.bin','e690d204276f5d923591da55ad11a9fb3bc04fe44357878573ff53dd66f13124'))
    signed_loader(a,probe==4)
    L('verify.raw');a.b.extend(frozen('r22l/verify.bin','3f31e60d9e67c95c3417d17247418799e7330a84cdbbee72df8616f47a667f89'))
    return dynamic_elf(a)

def frozen(path,digest):
    raw=(R.parent/path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest,path
    return raw

def dynamic_elf(a):
    base=0x400000
    L=a.label
    names=b'\0libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0'
    L('str');a.b.extend(names)
    L('sym');a.b.extend(bytes(24))
    for n in (b'sodium_init',b'crypto_sign_verify_detached'):
        a.b.extend(pack('IBBHQQ',names.index(n),18,0,0,0,0))
    L('hash');a.b.extend(pack('6I',1,3,1,0,2,0))
    L('rela')
    rw=(len(a.b)+48+4095)&~4095
    for i in (1,2):
        a.b.extend(pack('QQq',base+rw+8*(i-1),(i<<32)|6,0))
    a.b.extend(bytes(rw-len(a.b)))
    L('sodium.init');a.b.extend(bytes(8))
    L('sodium.verify');a.b.extend(bytes(8))
    L('dyn')
    at=lambda n:base+a.labels[n]
    for tag,val in [(1,1),(4,at('hash')),(5,at('str')),(6,at('sym')),(10,len(names)),(11,24),(7,at('rela')),(8,48),(9,24),(0,0)]:
        a.b.extend(pack('QQ',tag,val))
    header=pack('16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,at('start'),64,0,0,64,56,7,0,0,0)
    for t,f,o,n,align in [(6,4,64,392,8),(3,4,456,28,1),(1,5,0,rw,4096),(1,6,rw,176,4096),(2,6,rw+16,160,8),(0x6474e552,4,rw,176,1),(0x6474e551,6,0,0,16)]:
        mem=4096 if (t==1 and f==6) or t==0x6474e552 else n
        header+=pack('IIQQQQQQ',t,f,o,base+o,base+o,n,mem,align)
    a.b[:456]=header
    return a.finish()

if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else R
    out.mkdir(parents=True,exist_ok=True)
    for name,probe in [('lifecycle',0),('lifecycle-before',1),('lifecycle-after',2),('lifecycle-snapshot',3),('lifecycle-open',4)]:
        b=lifecycle(probe)
        (out/name).write_bytes(b)
        (out/name).chmod(0o755)
        (out/(name+'.hex')).write_text(b.hex(' ')+'\n')
        print(name,len(b),hashlib.sha256(b).hexdigest())
