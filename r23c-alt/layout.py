"""Literal x86-64 bytes, rel32 relocation and data/header packing, no instruction generator."""
import hashlib,pathlib,struct,argparse
R=pathlib.Path(__file__).resolve().parent
class Image:
    def __init__(self): self.b=bytearray();self.labels={};self.fix=[]
    def h(self,s): self.b.extend(bytes.fromhex(s))
    def label(self,s): assert s not in self.labels;self.labels[s]=len(self.b)
    def rel(self,prefix,target): self.h(prefix);self.fix.append((len(self.b),target));self.b.extend(b'\0'*4)
    def finish(self):
        for off,t in self.fix: struct.pack_into('<i',self.b,off,self.labels[t]-off-4)
        return bytes(self.b)
def elf(code):
    n=176+len(code)
    return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,n,n,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def layout(diag=False):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);neg=lambda t:j('0f88',t)
    # Entry stack: argc launcher root c|s data; save data argument before reserving scratch.
    h('48833c2404');nz('usage');h('488b442418 803863');z('check');h('803873');nz('usage');h('80780100');nz('usage')
    j('4c8d35','snapshot.path');j('4c8d3d','snapshot.hash');j('e9','args')
    L('check');h('80780100');nz('usage');j('4c8d35','check.path');j('4c8d3d','check.hash')
    L('args');h('488b6c2420 4881ec00100000')
    # fcntl(F_GETFD) on 0..2 (preserve meaning of data descriptors).
    h('4531ed')
    L('std');h('b848000000 4489ef be01000000 0f05 4885c0');neg('reject');h('41ffc5 4183fd03');nz('std')
    # Root selected by caller, O_PATH|O_DIRECTORY|O_CLOEXEC, no symlink/magic links.
    # actual root in original entry stack at new rsp+0x1010.
    h('488bb42410100000 bf9cffffff');j('488d15','root.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('4189c4')
    # Confined fixed relative path, O_PATH before any readable open.
    h('4489e7 4c89f6');j('488d15','file.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('89c3')
    h('b805000000 89df 4889e6 0f05 4885c0');nz('reject')
    h('817c2418ed810000');nz('reject');h('48837c241001');nz('reject');h('48817c24302a070000');nz('reject')
    # Render O_PATH descriptor under trusted procfs, backwards decimal.
    h('488dbc247f020000 c60700 89d8 b90a000000')
    L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal')
    h('4883ef0e 4989f8');j('488d35','proc');h('b90e000000 fc f3a4')
    h('b801010000 bf9cffffff 4c89c6 ba00080800 4531d2 0f05 4885c0');neg('reject');h('4189c5')
    h('b805000000 4489ef 488db42400010000 0f05 4885c0');nz('reject')
    for off in ('00','08','10','18','30'):
        # compare exact metadata qwords (device, inode, nlink, mode+uid, length)
        h('488b4424'+off+' 483b8424'+struct.pack('<I',0x100+int(off,16)).hex());nz('reject')
    # Close O_PATH and root (source readable descriptor r13).
    h('b803000000 89df 0f05 4885c0');nz('reject');h('b803000000 4489e7 0f05 4885c0');nz('reject')
    # Read exact bytes into private stack; helper takes EDI fd.
    h('4489ef');j('e8','read.exact')
    h('b803000000 4489ef 0f05 4885c0');nz('reject')
    # Private executable anonymous file; no fallback if kernel rejects executable memfd.
    j('488d3d','memname');h('be13000000 b83f010000 0f05 4885c0');neg('reject');h('4189c4')
    h('4c8d842400040000 41b92a070000')
    L('write');h('b801000000 4489e7 4c89c6 4c89ca 0f05 4883f8fc');z('write');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');nz('write')
    # Seal completely BEFORE verification; confirm kernel seal mask includes all four standard seals.
    h('b848000000 4489e7 be09040000 ba0f000000 0f05 4885c0');nz('reject')
    h('b848000000 4489e7 be0a040000 31d2 0f05 4885c0');neg('reject')
    h('83e00f 83f80f');nz('reject')
    # lseek(fd,0,SEEK_SET), read exact immutable bytes back and require EOF.
    h('b808000000 4489e7 31f6 31d2 0f05 4885c0');nz('reject')
    h('4489e7');j('e8','read.exact')
    # SHA over sealed readback (call stack aligned via entry scratch).
    h('488dbc2400040000 be2a070000 488d942400030000');j('e8','sha')
    h('85c0');nz('reject');h('4c89fe 488dbc2400030000 b920000000 fc f3a6');nz('reject')
    # Optional test-only checkpoint, STOP after verification, before same-FD execution.
    if diag:
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('reject')
    # argv = {fixed selected relative component name, original data path, NULL}, empty environment.
    h('4c893424 48896c2408 48c744241000000000 48c744241800000000')
    h('4489e7');j('488d35','empty');h('4889e2 4c8d542418 41b800100000 b842010000 0f05')
    j('e9','reject')
    L('usage');h('bf40000000');j('e9','exit')
    L('reject');h('bf7d000000')
    L('exit');h('b83c000000 0f05 0f0b')
    # read helper: return address at [rsp]; use caller buffer [rsp+0x408..].
    L('read.exact');h('4c8d842408040000 41b92a070000')
    L('read.loop');h('31c0 4c89c6 4c89ca 0f05 4883f8fc');z('read.loop');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');nz('read.loop')
    L('eof');h('31c0 488db42488030000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('reject');h('c3')
    L('root.how');a.b.extend(struct.pack('<QQQ',0x290000,0,6))
    L('file.how');a.b.extend(struct.pack('<QQQ',0x280000,0,15))
    L('proc');a.b.extend(b'/proc/self/fd/')
    L('memname');a.b.extend(b'pz-verified-component\0')
    L('empty');a.b.append(0)
    L('check.path');a.b.extend(b'bin/store-check\0')
    L('snapshot.path');a.b.extend(b'bin/store-snapshot\0')
    L('check.hash');a.b.extend(bytes.fromhex('ba8c08a6c33a4dbcc5d73134afc42dc29b3beb45969c937df01093545aa68e7e'))
    L('snapshot.hash');a.b.extend(bytes.fromhex('9a9cd168afb6774511a0e8edb8f73c77b6f53cecceb82fcd1e58281aef1bc55a'))
    sha=(R.parent/'r22i/sha256.bin').read_bytes()
    assert len(sha)==965 and hashlib.sha256(sha).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
    L('sha');a.b.extend(sha)
    return elf(a.finish())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('dest',type=pathlib.Path);p.add_argument('--diagnostic',action='store_true');args=p.parse_args()
    b=layout(args.diagnostic);args.dest.write_bytes(b);args.dest.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
