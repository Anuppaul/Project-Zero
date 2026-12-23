"""Literal instruction bytes, rel32 relocation and data/ELF packing only."""
import hashlib,json,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22i'))
from sha import Image,imm
def elf(code):
    size=176+len(code)
    return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def layout():
    raw=(R.parent/'r23a/profile.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'
    files=json.loads(raw)['entries']+[dict(path='profile.json',size=len(raw),mode=420,sha256=hashlib.sha256(raw).hexdigest())]
    dirs={'.':set()}
    for e in files:
        p=pathlib.PurePosixPath(e['path']); assert not p.is_absolute() and '..' not in p.parts and e['size']<=32768
        for i,part in enumerate(p.parts):
            parent='/'.join(p.parts[:i]) or '.'
            dirs.setdefault(parent,set()).add(part)
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);neg=lambda t:j('0f88',t);call=lambda t:j('e8',t)
    # argc exactly 2. root opened with directory-only, no symlink traversal.
    h('48833c2402');nz('usage');h('488b742410 bf9cffffff')
    j('488d15','root.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('4189c4')
    for i,(p,children) in enumerate(sorted(dirs.items())):
        j('488d35','dir'+str(i));h('ba'+imm(len(children)));call('directory')
    for i,e in enumerate(files):
        j('488d35','path'+str(i));h('ba'+imm(e['size'])+' b9'+imm(0o100000|e['mode']));j('4c8d05','hash'+str(i));call('file')
    h('31ff');j('e9','exit')
    L('usage');h('bf01000000');j('e9','exit')
    L('reject');h('bf02000000')
    L('exit');h('b83c000000 0f05 0f0b')
    # directory(path RSI, count EDX); call frame stat at rsp, buf rsp+0x400, 32 KiB.
    L('directory');h('4881ec08900000 4189d5 4489e7');j('488d15','dir.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('89c3')
    h('b805000000 89df 4889e6 0f05 4885c0');nz('reject')
    h('817c2418c0410000');nz('reject')
    L('dir.read');h('b8d9000000 89df 488db42400040000 ba00800000 0f05 4883f8fc');z('dir.read');h('4885c0');neg('reject');z('dir.end')
    h('4989c7 4c8db42400040000')
    L('dir.record');h('4983ff18');j('0f82','reject')
    h('410fb74610 83f818');j('0f82','reject');h('4c39f8');j('0f87','reject')
    # skip only exact "." and ".."; kernel supplies NUL terminated name.
    h('41807e132e');nz('dir.count');h('41807e1400');z('dir.next');h('41807e142e');nz('dir.count');h('41807e1500');z('dir.next')
    L('dir.count');h('4585ed');z('reject');h('41ffcd')
    L('dir.next');h('4901c6 4929c7');nz('dir.record');j('e9','dir.read')
    L('dir.end');h('4585ed');nz('reject');h('b803000000 89df 0f05 4885c0');nz('reject');h('4881c408900000 c3')
    # file(path RSI, size EDX, mode ECX, digest R8). Pin O_PATH before opening readable FD.
    L('file');h('4881ec08900000 4189d5 4189ce 4d89c7 4489e7');j('488d15','file.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('89c3')
    h('b805000000 89df 4889e6 0f05 4885c0');nz('reject')
    h('4439742418');nz('reject');h('48837c241001');nz('reject');h('4c396c2430');nz('reject')
    # Render FD decimal backwards, prefix trusted procfs path.
    h('488dbc247f020000 c60700 89d8 b90a000000')
    L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal')
    h('4883ef0e 4989f8');j('488d35','proc');h('b90e000000 fc f3a4')
    h('b801010000 bf9cffffff 4c89c6 ba00080800 4531d2 0f05 4885c0');neg('reject');h('89c5')
    h('b805000000 89ef 488db42400010000 0f05 4885c0');nz('reject')
    # same dev/inode, exact mode, size, single link on opened inode.
    h('488b0424 483b842400010000');nz('reject');h('488b442408 483b842408010000');nz('reject')
    h('4439b42418010000');nz('reject');h('4883bc241001000001');nz('reject');h('4c39ac2430010000');nz('reject')
    h('b803000000 89df 0f05 4885c0');nz('reject')
    h('4c8d842400040000 4d89e9')
    L('read');h('4d85c9');z('eof');h('31c0 89ef 4c89c6 4c89ca 0f05 4883f8fc');z('read');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','read')
    L('eof');h('31c0 89ef 488db42400030000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('reject')
    # recheck metadata after read; detect changed ctime/mtime on open inode.
    h('b805000000 89ef 488db42400010000 0f05 4885c0');nz('reject')
    for off in (0,8,16,24,48,88,96,104,112):
        h('488b8424'+imm(off)+' 483b8424'+imm(0x100+off));nz('reject')
    h('b803000000 89ef 0f05 4885c0');nz('reject')
    h('488dbc2400040000 4c89ee 488d942400020000');call('sha');h('85c0');nz('reject')
    h('4c89fe 488dbc2400020000 b920000000 fc f3a6');nz('reject');h('4881c408900000 c3')
    L('root.how');a.b.extend(struct.pack('<QQQ',0x90000,0,6)) # O_DIRECTORY|CLOEXEC
    L('dir.how');a.b.extend(struct.pack('<QQQ',0x90000,0,15))
    L('file.how');a.b.extend(struct.pack('<QQQ',0x280000,0,15))
    L('proc');a.b.extend(b'/proc/self/fd/')
    for i,p in enumerate(sorted(dirs)):L('dir'+str(i));a.b.extend(p.encode()+b'\0')
    for i,e in enumerate(files):
        L('path'+str(i));a.b.extend(e['path'].encode()+b'\0')
        L('hash'+str(i));a.b.extend(bytes.fromhex(e['sha256']))
    sha=(R.parent/'r22i/sha256.bin').read_bytes();assert hashlib.sha256(sha).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
    L('sha');a.b.extend(sha)
    return elf(a.finish())
if __name__=='__main__':
    dest=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'verify-profile'
    b=layout();dest.write_bytes(b);dest.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
