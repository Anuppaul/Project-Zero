"""Native AMD64 literal bytes; ELF/data layout and rel32 fixups only."""
import hashlib,sys
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22l'))
from layout import Image,pack
def imm(n):return pack('I',n).hex()
def executable(raw,consumer=False,probe=False):
    base=0x400000
    a=Image()
    h,j,L=a.h,a.rel,a.mark
    z=lambda t:j('0f84',t)
    nz=lambda t:j('0f85',t)
    neg=lambda t:j('0f88',t)
    a.b.extend(bytes(64+7*56))
    L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
    L('start')
    if consumer:
        # argc 2, exact one ASCII selector 0..3, preserve selector r15d.
        h('48833c2402');nz('reject');h('488b442410 80780100');nz('reject')
        h('0fb638 83ef30 83ff03');j('0f87','reject');h('4189ff')
    j('ff15','init');h('85c0');neg('io')
    # metadata at 0..0x3ff, data at 0x400. R12=buffer, R14d=memfd.
    h('4881ec00ec0000 4c8da42400040000')
    if not consumer:
        # Require all standard descriptors present before allocating an fd.
        for fd in range(3):
            h('b848000000 bf'+imm(fd)+' be01000000 31d2 0f05 4885c0');neg('io')
        # Require connected AF_UNIX stream/seqpacket transport (sendmsg checks peer).
        for opt in (39,3): # SO_DOMAIN, SO_TYPE
            h('c784248400000004000000 b837000000 bf01000000 be01000000 ba'+imm(opt)+' 4c8d942480000000 4c8d842484000000 0f05 4885c0');nz('io')
            h('83bc248400000004');nz('io')
            h('83bc248000000001')
            if opt==39:nz('io')
            else:
                z('type.ok');h('83bc248000000005');nz('io');L('type.ok')
        # bounded read of record through EOF, require exactly 59326 bytes.
        h('4d89e0 41b9bfe70000')
        L('input');h('31c0 31ff 4c89c6 4489ca 0f05 4883f8fc');z('input')
        h('4885c0');neg('io');z('input.eof')
        h('4901c0 4129c1');nz('input');j('e9','reject')
        L('input.eof');h('4183f901');nz('reject')
        # MFD_CLOEXEC|ALLOW_SEALING|NOEXEC_SEAL.
        j('488d3d','mem.name');h('be0b000000 b83f010000 0f05 4885c0');neg('io');h('4189c6')
        h('4d89e0 41b9bee70000')
        L('copy');h('b801000000 4489f7 4c89c6 4489ca 0f05 4883f8fc');z('copy')
        h('4885c0');j('0f8e','io');h('4901c0 4129c1');nz('copy')
        h('b85b000000 4489f7 be00010000 0f05 4885c0');nz('io')
        h('b848000000 4489f7 be09040000 ba3f000000 0f05 4885c0');nz('io')
    else:
        h('4531f6') # fd0, no path opens or data from stdin offset
    # Seals and regular file metadata before reading. No executable mode.
    h('b848000000 4489f7 be0a040000 31d2 0f05 4883f83f');nz('reject')
    h('b805000000 4489f7 4889e6 0f05 4885c0');nz('io')
    h('817c241800810000');nz('reject')
    h('48817c2430bee70000');nz('reject')
    # pread entire sealed record through EOF, independent of shared file offset.
    h('4d89e0 41b9bfe70000 4531d2')
    L('sealed');h('b811000000 4489f7 4c89c6 4489ca 0f05 4883f8fc');z('sealed')
    h('4885c0');neg('io');z('sealed.eof')
    h('4901c0 4901c2 4129c1');nz('sealed');j('e9','reject')
    L('sealed.eof');h('4183f901');nz('reject')
    h('4c89e7 bebee70000');j('488b15','verify');j('e8','raw');h('85c0');nz('reject')
    if consumer:
        # Copy selected artifact from verified private readback. No path reopens.
        for i,(off,n) in enumerate(((256,10116),(10372,41012),(51384,4877),(56261,3065))):
            h('4183ff'+f'{i:02x}');nz('next'+str(i))
            h('4d8d8424'+imm(off)+' 41b9'+imm(n));j('e9','write')
            L('next'+str(i))
        j('e9','reject')
        L('write');h('b801000000 bf01000000 4c89c6 4489ca 0f05 4883f8fc');z('write')
        h('4885c0');j('0f8e','io');h('4901c0 4129c1');nz('write')
    else:
        if probe:
            # Test-only post-verify stop before descriptor publication.
            h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('io')
        # msghdr at rsp+0x100, iovec +0x140, cmsg +0x150, marker +0x180.
        h('488dbc2400010000 31c0 b910000000 fc f348ab')
        h('488d842440010000 4889842410010000 48c784241801000001000000')
        h('488d842450010000 4889842420010000 48c784242801000018000000')
        h('488d842480010000 4889842440010000 48c784244801000001000000')
        h('48c784245001000014000000 c784245801000001000000 c784245c01000001000000')
        h('4489b42460010000 c68424800100005a')
        # sendmsg(stdout, &msg, MSG_NOSIGNAL); exactly one byte or fail.
        L('send');h('b82e000000 bf01000000 488db42400010000 ba00400000 0f05 4883f8fc');z('send')
        h('4883f801');nz('io')
    h('31ff');j('e9','exit')
    L('reject');h('bf01000000');j('e9','exit')
    L('io');h('bf02000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('mem.name');a.b.extend(b'pz-signed-release\0')
    L('raw');a.b.extend(raw)
    names=b'\0libsodium.so.23\0sodium_init\0crypto_sign_verify_detached\0'
    L('str');a.b.extend(names)
    L('sym');a.b.extend(bytes(24))
    for n in (b'sodium_init',b'crypto_sign_verify_detached'):
        a.b.extend(pack('IBBHQQ',names.index(n),18,0,0,0,0))
    L('hash');a.b.extend(pack('6I',1,3,1,0,2,0))
    L('rela')
    for i in (1,2):a.b.extend(pack('QQq',base+4096+8*(i-1),(i<<32)|6,0))
    assert len(a.b)<4096
    a.b.extend(bytes(4096-len(a.b)))
    L('init');a.b.extend(bytes(8))
    L('verify');a.b.extend(bytes(8))
    L('dyn')
    at=lambda n:base+a.labels[n]
    for tag,val in [(1,1),(4,at('hash')),(5,at('str')),(6,at('sym')),(10,len(names)),(11,24),(7,at('rela')),(8,48),(9,24),(0,0)]:
        a.b.extend(pack('QQ',tag,val))
    header=pack('16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,at('start'),64,0,0,64,56,7,0,0,0)
    for t,f,o,n,align in [(6,4,64,392,8),(3,4,456,28,1),(1,5,0,4096,4096),(1,6,4096,176,4096),(2,6,4112,160,8),(0x6474e552,4,4096,176,1),(0x6474e551,6,0,0,16)]:
        header+=pack('IIQQQQQQ',t,f,o,base+o,base+o,n,n,align)
    a.b[:456]=header
    return a.finish()

if __name__=='__main__':
    out=Path(sys.argv[1]) if len(sys.argv)>1 else R
    raw=(R.parent/'r23d/verify-release.bin').read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='5999757d9696ed2ea632821894b4213a0e3039dc1b357706f5230ebf8c8309d5'
    for name,consumer,probe in [('admit-release',False,False),('admit-probe',False,True),('consume-release',True,False)]:
        b=executable(raw,consumer,probe)
        (out/name).write_bytes(b);(out/name).chmod(0o755)
        (out/(name+'.hex')).write_text(b.hex(' ')+'\n')
        print(name,len(b),hashlib.sha256(b).hexdigest())
