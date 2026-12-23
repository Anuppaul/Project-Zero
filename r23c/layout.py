"""Direct literal x86-64 instruction bytes; data, relocations and ELF packing only."""
import hashlib,json,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22i'))
from sha import Image,imm
def elf(code):
    size=176+len(code)
    return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def layout(probe=False):
    raw=(R.parent/'r23a/profile.json').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'
    entries=[e for e in json.loads(raw)['entries'] if e['path'].startswith('bin/store-') or e['path']=='bin/local-exchange']
    assert len(entries)==6 and all(e['mode']==0o755 and 0<e['size']<=8192 for e in entries)
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);neg=lambda t:j('0f88',t);call=lambda t:j('e8',t)
    h('4989e7 49833f04');j('0f82','usage');h('49833f05');j('0f87','usage')
    for i,e in enumerate(entries):
        name=e['path'].split('/')[1]
        h('498b7718');j('488d3d','name'+str(i));h('b9'+imm(len(name)+1)+' fc f3a6');nz('next'+str(i))
        if name!='local-exchange':
            h('49833f04');nz('usage')
        h('41bd'+imm(e['size']));j('4c8d35','hash'+str(i));j('488d35','path'+str(i));j('e9','selected')
        L('next'+str(i))
    j('e9','usage')
    # frame: stat0=0, stat1=0x100, digest=0x200, proc string=0x240, data=0x400.
    L('selected');h('4881ec00240000 4889b42480020000')
    # Require all stdio descriptors present so private FD allocation cannot collide.
    for fd in range(3):
        h('b848000000 bf'+imm(fd)+' be01000000 31d2 0f05 4885c0');neg('reject')
    # Open root directory (no symlinks/magiclinks on path), then selected file below root.
    h('498b7710 bf9cffffff');j('488d15','root.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('4189c4')
    h('b805000000 4489e7 4889e6 0f05 4885c0');nz('reject');h('817c2418c0410000');nz('reject')
    h('4489e7 488bb42480020000');j('488d15','file.how');h('41ba18000000 b8b5010000 0f05 4885c0');neg('reject');h('89c3')
    h('b805000000 89df 4889e6 0f05 4885c0');nz('reject')
    h('817c2418ed810000');nz('reject');h('48837c241001');nz('reject');h('4c396c2430');nz('reject')
    # decimal FD path; trusted procfs reopens pinned regular inode, no pathname race.
    h('488dbc247f020000 c60700 89d8 b90a000000')
    L('decimal');h('31d2 f7f1 80c230 48ffcf 8817 85c0');nz('decimal')
    h('4883ef0e 4989f8');j('488d35','proc');h('b90e000000 fc f3a4')
    h('b801010000 bf9cffffff 4c89c6 ba00080800 4531d2 0f05 4885c0');neg('reject');h('89c5')
    h('b805000000 89ef 488db42400010000 0f05 4885c0');nz('reject')
    for off in (0,8,16,24,48):
        h('488b8424'+imm(off)+' 483b8424'+imm(0x100+off));nz('reject')
    h('b803000000 89df 0f05 4885c0');nz('reject');h('b803000000 4489e7 0f05 4885c0');nz('reject')
    # copy exact source length and require EOF; sealed hash (not source metadata) authoritative.
    call('read.exact')
    h('b803000000 89ef 0f05 4885c0');nz('reject')
    # memfd_create(name, MFD_CLOEXEC|MFD_ALLOW_SEALING|MFD_EXEC)
    j('488d3d','mem.name');h('be13000000 b83f010000 0f05 4885c0');neg('reject');h('89c5')
    h('4c8d842400040000 4d89e9')
    L('write');h('4d85c9');z('written');h('b801000000 89ef 4c89c6 4c89ca 0f05 4883f8fc');z('write');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','write')
    L('written');h('b85b000000 89ef be40010000 0f05 4885c0');nz('reject') # fchmod 0500
    h('b848000000 89ef be09040000 ba3f000000 0f05 4885c0');nz('reject') # F_ADD_SEALS
    h('b848000000 89ef be0a040000 31d2 0f05 4883f83f');nz('reject') # F_GET_SEALS exact
    h('b805000000 89ef 4889e6 0f05 4885c0');nz('reject')
    h('817c241840810000');nz('reject');h('4c396c2430');nz('reject')
    h('b808000000 89ef 31f6 31d2 0f05 4885c0');nz('reject')
    call('read.exact') # authoritative read after sealing
    h('488dbc2400040000 4c89ee 488d942400020000');call('sha');h('85c0');nz('reject')
    h('4c89f6 488dbc2400020000 b920000000 fc f3a6');nz('reject')
    # test-only checkpoint after seal/hash, before execution.
    if probe:
        # Direct adversarial syscalls against the writable-open memfd after all seals.
        # pwrite64(fd, buffer, 1, 0), ftruncate smaller/larger, fchmod remove execute bit.
        h('b812000000 89ef 488db42400040000 ba01000000 4531d2 0f05 4883f8ff');nz('reject')
        h('b84d000000 89ef 498d75ff 0f05 4883f8ff');nz('reject')
        h('b84d000000 89ef 498d7501 0f05 4883f8ff');nz('reject')
        h('b85b000000 89ef be00010000 0f05 4883f8ff');nz('reject')
        h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('reject')
    # close_range(CLOEXEC): no ambient FDs survive exec except stdio.
    h('b8b4010000 bf03000000 beffffffff ba04000000 0f05 4885c0');nz('reject')
    # PR_SET_NO_NEW_PRIVS,1 (no elevated exec), no other prctl policy.
    h('b89d000000 bf26000000 be01000000 31d2 4531d2 4531c0 0f05 4885c0');nz('reject')
    # execveat(fd, "", &argv[2], &argv[argc], AT_EMPTY_PATH).
    # argv[argc] is NULL and doubles as empty envp.
    h('89ef');j('488d35','empty');h('498d5718 498b07 4d8d54c708 41b800100000 b842010000 0f05')
    j('e9','reject')
    L('usage');h('bf7c000000');j('e9','exit')
    L('reject');h('bf7d000000')
    L('exit');h('b83c000000 0f05 0f0b')
    # Call frame temporarily pushes return address; offsets +8 from normal frame.
    L('read.exact');h('4c8d842408040000 4d89e9')
    L('read');h('4d85c9');z('eof');h('31c0 89ef 4c89c6 4c89ca 0f05 4883f8fc');z('read');h('4885c0');j('0f8e','reject');h('4901c0 4929c1');j('e9','read')
    L('eof');h('31c0 89ef 488db42408030000 ba01000000 0f05 4883f8fc');z('eof');h('4885c0');nz('reject');h('c3')
    L('root.how');a.b.extend(struct.pack('<QQQ',0x90000,0,6))
    L('file.how');a.b.extend(struct.pack('<QQQ',0x280000,0,15))
    L('proc');a.b.extend(b'/proc/self/fd/')
    L('mem.name');a.b.extend(b'pz-verified\0')
    L('empty');a.b.extend(b'\0')
    for i,e in enumerate(entries):
        L('name'+str(i));a.b.extend(e['path'].split('/')[1].encode()+b'\0')
        L('path'+str(i));a.b.extend(e['path'].encode()+b'\0')
        L('hash'+str(i));a.b.extend(bytes.fromhex(e['sha256']))
    sha=(R.parent/'r22i/sha256.bin').read_bytes();assert hashlib.sha256(sha).hexdigest()=='e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000'
    L('sha');a.b.extend(sha)
    return elf(a.finish())
if __name__=='__main__':
    dest=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'launch-static'
    b=layout('--probe' in sys.argv[2:]);dest.write_bytes(b);dest.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
