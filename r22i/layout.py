"""Literal x86-64 external loader; reuse exact frozen resolver and native hash."""
import pathlib,sys,struct,hashlib
from sha import sha256,Image,imm
R=pathlib.Path(__file__).resolve().parent
H=R.parent/'r22h'
SIZE=6335;MAP=8192
PIN=bytes.fromhex('a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290')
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
    j('488d35','pin');h('488dbc24a0000000 b920000000 fc f3a6');nz('fail')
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
    L('pin');a.b.extend(PIN)
    L('sha');a.b.extend(sha256())
    L('resolve');a.b.extend((H/'resolver.bin').read_bytes())
    return a.finish()

def fixture(load,resolve):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    call=lambda t:j('e8',t)
    # Original stack in RBX, mode in EBP, stack frame R12.
    # argv: external package path, optional a/b/f.
    h('4889e3 31ed 48833b02');z('args.ok')
    h('48833b03');nz('bad.input')
    h('488b4318 80780100');nz('bad.input')
    h('803861');z('args.ok');h('803862');z('args.bound');h('803866');nz('bad.input')
    h('bd02000000');j('e9','args.ok')
    L('args.bound');h('bd01000000')
    L('args.ok');h('4881ec80010000 4989e4 488b7b10')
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
    L('loader');a.b.extend(load)
    L('resolve');a.b.extend(resolve)
    code=a.finish();size=176+len(code)
    elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
    return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
    catalog=(H/'network-sdk.bin').read_bytes();assert len(catalog)==SIZE and hashlib.sha256(catalog).digest()==PIN
    load=loader();elf=fixture(load,(H/'resolver.bin').read_bytes())
    for name,raw in [('sha256.bin',sha256()),('loader.bin',load),('exchange',elf)]:
        p=out/name;p.write_bytes(raw);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n')
        if name=='exchange':p.chmod(0o755)
        print(name,len(raw),hashlib.sha256(raw).hexdigest())
