"""Exact frozen blobs, catalog data packing, new literal x86-64 bytes; no assembly."""
import pathlib,struct,sys,hashlib,json
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22d2'))
from resolver import Image
BLOBS=(('bootstrap',R.parent/'r22d2'/'bootstrap.bin'),('receiver',R.parent/'r22f'/'engine.bin'),('client',R.parent/'r22g'/'engine.bin'))
EXPORTS=(('boot',1,0),('receiver.init',2,0),('receiver.step',2,0x86),('client.init',3,0),('client.step',3,0xaa))
HEADER=160
def catalog():
    body=bytearray();components=[]
    for cid,(name,p) in enumerate(BLOBS,1):
        while (HEADER+len(body))%16:body.append(0)
        offset=HEADER+len(body);raw=p.read_bytes();body.extend(raw)
        components.append(dict(id=cid,name=name,abi=1,offset=offset,size=len(raw),sha256=hashlib.sha256(raw).hexdigest(),source=str(p.relative_to(R.parent))))
    exports=[dict(id=i,name=name,abi=1,component=cid,offset=components[cid-1]['offset']+entry) for i,(name,cid,entry) in enumerate(EXPORTS,1)]
    head=struct.pack('<8s6I',b'PZNETSDK',1,0,HEADER,HEADER+len(body),3,5)
    head+=b''.join(struct.pack('<4I',x['id'],x['abi'],x['offset'],x['size']) for x in components)
    head+=b''.join(struct.pack('<4I',x['id'],x['abi'],x['offset'],x['component']) for x in exports)
    assert len(head)==HEADER
    image=head+body
    manifest=dict(format='PZNETSDK',major=1,minor=0,header_bytes=HEADER,total_bytes=len(image),sha256=hashlib.sha256(image).hexdigest(),components=components,exports=exports)
    return bytes(image),manifest
def imm(value):return struct.pack('<I',value).hex()
def resolver(image):
    a=Image();h,L,j=a.h,a.label,a.rel
    # resolve(base RDI, len RSI, export_id EDX, abi ECX) -> address or zero
    L('resolve');h('4885ff');j('0f84','bad')
    h('4881fe'+imm(len(image)));j('0f85','bad')
    h('83f901');j('0f85','bad');h('83fa01');j('0f82','bad');h('83fa05');j('0f87','bad')
    h('4989f8 4801f7');j('0f82','bad')
    h('4c89c7 4189d1');j('488d35','expected')
    h('b9'+imm(HEADER)+' fc f3a6');j('0f85','bad')
    h('41ffc9 49c1e104 438b440858 4c01c0 c3')
    L('bad');h('31c0 c3')
    L('expected');a.b.extend(image[:HEADER])
    return a.finish()
def fixture(image,resolve):
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
    call=lambda t:j('e8',t)
    # Original stack in RBX, mode in EBP, stack frame R12.
    h('4889e3 31ed 48833b01');z('args.ok')
    h('48833b02');nz('bad.input')
    h('488b4310 80780100');nz('bad.input')
    h('803861');z('args.ok');h('803862');z('args.bound');h('803866');nz('bad.input')
    h('bd02000000');j('e9','args.ok')
    L('args.bound');h('bd01000000')
    L('args.ok');h('4881ec80010000 4989e4')
    # Resolve all five exports from the catalog, no hardcoded entry addresses.
    for i in range(1,6):
        j('488d3d','catalog');h('be'+imm(len(image))+' ba'+imm(i)+' b901000000')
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
    L('resolve');a.b.extend(resolve)
    while len(a.b)%16:h('90')
    L('catalog');a.b.extend(image)
    code=a.finish();size=176+len(code)
    elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
    return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
    image,manifest=catalog();resolve=resolver(image);elf=fixture(image,resolve)
    for name,raw in [('network-sdk.bin',image),('resolver.bin',resolve),('exchange',elf)]:
        p=out/name;p.write_bytes(raw);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n')
        if name=='exchange':p.chmod(0o755)
        print(name,len(raw),hashlib.sha256(raw).hexdigest())
    (out/'catalog.json').write_text(json.dumps(manifest,indent=2)+'\n')
