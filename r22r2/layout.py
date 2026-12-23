"""Native x86-64 bytes with Python relocation/ELF packing only."""
import pathlib,sys,hashlib,importlib.util
R=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('q_layout',R.parent/'r22q/layout.py')
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
P,Image,imm=Q.P,Q.Image,Q.imm
REC,TICKET,WIRE,RESP,SIZE=Q.REC,Q.TICKET,Q.WIRE,Q.RESP,P.SIZE
def consumer_loader(a,probe=False):
 h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
 # Inputs socket string, cache root string, deployment string, optional data FD (0 exchange).
 L('loader');h('53 4154 4155 4156 4157 4881ec00400000 4989fc 4989f5 4989d6 898c24043f0000')
 j('ff15','init');h('85c0');j('0f88','cl.bad')
 h('4c89e7');call('parse.fd');h('85c0');j('0f88','cl.bad');h('89c3')
 h('4c89ef');call('parse.fd');h('85c0');j('0f88','cl.bad');h('4189c5')
 h('4c89f7');call('dep');h('4885c0');z('cl.bad');h('4989c6')
 # Authority socket cannot also be the ping data socket (including dup alias).
 h('83bc24043f000000');z('cl.setup')
 h('3b9c24043f0000');z('cl.bad')
 h('b805000000 89df 488db42400380000 0f05 4885c0');nz('cl.bad')
 h('b805000000 8bbc24043f0000 488db42400390000 0f05 4885c0');nz('cl.bad')
 h('488b842400380000 483b842400390000');nz('cl.setup')
 h('488b842408380000 483b842408390000');z('cl.bad')
 L('cl.setup');h('4989e4 4d8dbc2400200000')
 call('deadline');h('85c0');nz('cl.bad')
 h('4c89e7 31c0 b9'+imm(TICKET)+' fc f3aa')
 h('48b8'+b'PZANCQ01'.hex()+' 49890424 4c89f6 498d7c2408 b910000000 fc f3a4')
 L('cl.nonce');h('b83e010000 498dbc24'+imm(TICKET)+' be20000000 31d2 0f05 4883f8fc');z('cl.nonce');h('4883f820');nz('cl.bad')
 h('89df 4c89e6 ba'+imm(WIRE));call('write.full');h('85c0');nz('cl.bad')
 h('b830000000 89df be01000000 0f05 4885c0');nz('cl.bad')
 h('89df 4c89fe ba'+imm(WIRE));call('read.eof');h('85c0');nz('cl.bad')
 h('b803000000 89df 0f05 4885c0');nz('cl.bad')
 h('48b8'+b'PZANCR01'.hex()+' 493907');nz('cl.bad')
 h('498d7f08 4c89f6 b910000000 fc f3a6');nz('cl.bad')
 h('498d7f18 498db424'+imm(TICKET)+' b920000000 fc f3a6');nz('cl.bad')
 h('498dbf'+imm(RESP)+' 4c89fe ba'+imm(RESP));j('488d0d','server.pub');j('ff15','verify');h('85c0');nz('cl.bad')
 h('49837f3800');nz('cl.bad')
 h('498d7f40 be'+imm(REC));j('488b15','verify');call('record.verify');h('85c0');nz('cl.bad')
 # Load read-only private signed cache; only authenticated byte match can become RX.
 h('4489ef');j('488d35','cl.active');j('488b15','verify');call('cl.signed');h('4885c0');z('cl.bad')
 h('4989c5 4889c7 498d7740 b9'+imm(REC)+' fc f3a6');nz('cl.unmap')
 h('b80a000000 4c89ef be00200000 ba05000000 0f05 4885c0');nz('cl.unmap')
 # Cancel startup deadline; preserve application's own prior deadlines.
 h('b825000000 31ff 0f05')
 if probe:
  h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('cl.unmap')
 h('498d85e8000000');j('e9','cl.ret')
 L('cl.unmap');h('b80b000000 4c89ef be00200000 0f05')
 L('cl.bad');h('31c0')
 L('cl.ret');h('4881c400400000 415f 415e 415d 415c 5b c3')
 L('cl.active');a.b.extend(b'cache.pkg\0')
 L('cl.signed');a.b.extend(P.loader(signed=True,execute=False))
 Q.common(a)
def ping(resolve,probe=False):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
    a.b.extend(bytes(64+7*56));L('entry')
    body=b'PZ-PING-1'
    # argv package, fd decimal 3..INT_MAX. Original stack RBX, FD EBP.
    h('4889e3 48833b05');nz('bad.args')
    h('488b7b28 31ed 31c9')
    L('digit');h('0fb607 84c0');z('digits.end')
    h('83e830 83f809');j('0f87','bad.args')
    h('486bed0a 4801c5 4881fdffffff7f');j('0f87','bad.args')
    h('ffc1 83f90a');j('0f87','bad.args');h('48ffc7');j('e9','digit')
    L('digits.end');h('85c9');z('bad.args');h('83fd03');j('0f82','bad.args')
    h('4881ec00010000 4989e4 488b7b10 488b7318 488b5320 89e9');call('loader');h('4885c0');z('bad.pkg');h('4989c5')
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
    return Q.elf(a)

def exchange(resolve,probe=False):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    call=lambda t:j('e8',t)
    a.b.extend(bytes(64+7*56));L('entry')
    # Original stack in RBX, mode in EBP, stack frame R12.
    # argv: external package path, optional a/b/f.
    h('4889e3 31ed 48833b04');z('args.ok')
    h('48833b05');nz('bad.input')
    h('488b4328 80780100');nz('bad.input')
    h('803861');z('args.ok');h('803862');z('args.bound');h('803866');nz('bad.input')
    h('bd02000000');j('e9','args.ok')
    L('args.bound');h('bd01000000')
    L('args.ok');h('4881ec80010000 4989e4 488b7b10 488b7318 488b5320 31c9')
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
    L('app.read.loop');h('31c0 31ff 0f05 4883f8fc');z('app.read.loop');h('4885c0');j('0f8e','app.io.bad')
    h('4801c6 4829c2');nz('app.read.loop')
    L('read.ok');h('31c0 c3')
    L('write.exact');h('4889f2 4889fe 4885d2');z('write.ok')
    L('app.write.loop');h('b801000000 bf01000000 0f05 4883f8fc');z('app.write.loop');h('4885c0');j('0f8e','app.io.bad')
    h('4801c6 4829c2');nz('app.write.loop')
    L('write.ok');h('31c0 c3')
    L('app.io.bad');h('b8ffffffff c3')
    consumer_loader(a,probe)
    L('resolve');a.b.extend(resolve)
    return Q.elf(a)


if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
 for name,raw in [('exchange',exchange(P.resolver())),('exchange-snapshot',exchange(P.resolver(),True)),('ping',ping(P.resolver()))]:
  p=out/name;p.write_bytes(raw);p.chmod(0o755);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');print(name,len(raw),hashlib.sha256(raw).hexdigest())
