"""R22-F1 wrapper-only literal bytes. Frozen R22-F raw engine unchanged."""
import pathlib,struct,sys,hashlib,importlib.util
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("frozen_layout",ROOT.parent/"r22f"/"layout.py")
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
Image=old.Image;bootstrap_image=old.bootstrap_image;raw_engine=old.raw_engine
def fixture(optim=True,diag=False):
 boot,bl=bootstrap_image();raw,el=raw_engine();a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
 # r13 count, rbx original initial stack, rbp SDK, r12 state base, r14 index, r15 data base until init
 h('4c8b2c24 49ffcd 4983fd01');j('0f82','args.bad');h('4983fd10');j('0f87','args.bad')
 h('4889e3 4889e7 31f6');j('e8','boot');h('4885c0');z('global.bad');h('4889c5')
 h('4881ec00090000 4989e4 4531f6')
 if diag:h('31c0 498dbc24a0080000 b904000000 fc f348ab')
 # parse all unique fds before adoption.
 L('parse.all');h('4a8b7cf310');j('e8','parsefd');h('83f803');j('0f8c','args.bad')
 h('31c9')
 L('dup.loop');h('4439f1');z('dup.done');h('413984cc00080000');z('args.bad');h('ffc1');j('e9','dup.loop')
 L('dup.done');h('438984f400080000 49ffc6 4d39ee');nz('parse.all')
 # bounded mmap count * 1MiB RW
 h('b809000000 31ff 4c89ee 48c1e614 ba03000000 41ba22000000 49c7c0ffffffff 4531c9 0f05 4885c0');j('0f88','global.bad')
 h('4989c7 4531f6')
 L('init.all');h('4c89f0 48c1e007 498d3c04 4889ee 438b94f400080000 4c89f1 48c1e114 4c01f9 41b800001000');j('e8','engine.init')
 h('49ffc6 4d39ee');nz('init.all')
 # configure phase-specific poll events, close terminal descriptors once.
 L('round');h('4531f6 4531ff')
 L('configure');h('4c89f0 48c1e007 498d1c04 837b2005');j('0f82','active')
 h('438bbc f400080000'.replace(' ','')) # edi = pollfd.fd
 h('83ff03');j('0f8c','configure.next')
 h('b803000000 0f05 43c784f400080000ffffffff');j('e9','configure.next')
 L('active');h('41ffc7 b801000000 837b2003');j('0f82','event.set');h('b804000000')
 L('event.set');h('438984f404080000')
 L('configure.next');h('49ffc6 4d39ee');nz('configure')
 h('4585ff');z('output.start')
 # poll all active fds, timeout 10ms to enforce even inactive peer deadlines.
 if diag:h('49ff8424a0080000')
 h('b807000000 498dbc2400080000 4c89ee ba0a000000 0f05 4885c0');j('0f89','poll.ok')
 h('4883f8fc');nz('global.bad')
 L('poll.ok');h('4531f6');
 if optim:h('4531ff')
 L('scan');h('4c89f0 48c1e007 498d3c04 837f2005');j('0f83','scan.next')
 if optim:h('8b5f24') # previous progress offset; callee preserves RBX
 h('4889ee 430fb794f406080000')
 if diag:
  h('49ff8424b0080000 85d2');z('count.normal.done');h('49ff8424b8080000');L('count.normal.done')
 j('e8','engine.step')
 if optim:
  # Only reuse successful full-quantum body progress (phase remains BODY).
  h('6643c784f4060800000000 83f801');nz('scan.next')
  h('4c89f0 48c1e007 498d3c04 8b4724 29d8 3d00100000');nz('scan.next')
  h('6643c784f4060800000100 41ffc7')
 L('scan.next');h('49ffc6 4d39ee');nz('scan')
 if optim:
  # At most one speculative scan before polling again. Only full-read peers
  # get ready=1. Everyone else still gets the no-ready deadline check.
  h('4585ff');z('round')
  if diag:h('49ff8424a8080000')
  h('4531f6')
  L('reuse.scan');h('4c89f0 48c1e007 498d3c04 837f2005');j('0f83','reuse.next')
  h('4889ee 430fb794f406080000')
  if diag:
   h('49ff8424b0080000 85d2');z('count.reuse.done');h('49ff8424b8080000');L('count.reuse.done')
  j('e8','engine.step')
  L('reuse.next');h('49ffc6 4d39ee');nz('reuse.scan')
 j('e9','round')
 # Output after all network sessions terminal. 24-byte LE index/status/len/hash, followed by body on success.
 L('output.start');h('4531f6 4531ff')
 L('output');h('4c89f0 48c1e007 498d1c04 4589b42480080000 41c784248408000000000000 837b2005');z('output.success')
 h('41bf01000000 41c784248408000001000000 49c784248808000000000000 49c784249008000000000000');j('e9','output.header')
 L('output.success');h('488b4328 4989842488080000 488b4330 4989842490080000')
 L('output.header');h('498dbc2480080000 be18000000');j('e8','write');h('85c0');nz('args.bad')
 h('837b2005');nz('output.next');h('488b7b38 488b7328');j('e8','write');h('85c0');nz('args.bad')
 L('output.next');h('49ffc6 4d39ee');nz('output')
 if diag:h('b801000000 bf02000000 498db424a0080000 ba20000000 0f05')
 h('4489ff');j('e9','exit')
 L('args.bad');h('bf01000000');j('e9','exit')
 L('global.bad');h('bf02000000')
 L('exit');h('b83c000000 0f05 0f0b')
 L('parsefd');h('31c0 31c9')
 L('parse.loop');h('0fb617 85d2');z('parse.end');h('ffc1 83f90a');j('0f87','parse.bad')
 h('83ea30 83fa09');j('0f87','parse.bad');h('486bc00a 4801d0 483dffffff7f');j('0f87','parse.bad')
 h('48ffc7');j('e9','parse.loop')
 L('parse.end');h('85c9');z('parse.bad');h('c3')
 L('parse.bad');h('b8ffffffff c3')
 L('write');h('4889f2 4889fe 4885d2');z('write.ok')
 L('write.loop');h('b801000000 bf01000000 0f05 4883f8fc');z('write.loop');h('4885c0');j('0f8e','write.bad')
 h('4801c6 4829c2');nz('write.loop')
 L('write.ok');h('31c0 c3')
 L('write.bad');h('b8ffffffff c3')
 off=len(a.b);a.b.extend(raw);a.labels.update({k:off+v for k,v in el.items()})
 off=len(a.b);a.b.extend(boot);a.labels.update({k:off+v for k,v in bl.items()})
 code=a.finish();size=176+len(code)
 elf=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+176,64,0,0,64,56,2,0,0,0)
 return elf+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code

if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT;out.mkdir(exist_ok=True,parents=True)
 assert fixture(False,False)==(ROOT.parent/'r22f'/'server').read_bytes()
 for name,opt,diag in [('server',True,False),('diag-frozen',False,True),('diag-reuse',True,True)]:
  raw=fixture(opt,diag);p=out/name;p.write_bytes(raw);p.chmod(0o755);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');print(name,len(raw),hashlib.sha256(raw).hexdigest())
