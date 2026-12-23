"""Literal x86-64 bytes; only relocations and ELF packing in Python."""
import pathlib,sys,struct,hashlib,importlib.util
R=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('p_layout',R.parent/'r22p/layout.py')
P=importlib.util.module_from_spec(spec);spec.loader.exec_module(P)
Image,imm=P.Image,P.imm
REC=6567;SIGNED=6599;TICKET=6663;WIRE=6695;RESP=6631
AUTH=bytes.fromhex('43f8bd7e8282b9b760c7dde00b60d27b661348b6aa6b1019aa257e8c7bc19870')
SERVER=bytes.fromhex('9c19c18521a86a630242076f8c9e5300d873194c7936e4cb5d8f448f2ac76ebf')
RECORD_VERIFY=P.record_verifier()
def ticket_verify():
 a=Image();h,L,j=a.h,a.label,a.rel
 h('53 4154 4155 4889fb 4989d4')
 h('4881fe'+imm(TICKET));j('0f85','bad')
 h('48b8'+b'PZANCQ01'.hex()+' 483903');j('0f85','bad')
 h('48837b1801');j('0f85','bad')
 h('488dbb'+imm(SIGNED)+' 4889de ba'+imm(SIGNED));j('488d0d','key');h('41ffd4 85c0');j('0f85','bad')
 h('488d7b20 be'+imm(REC)+' 4c89e2');j('e8','record');j('e9','end')
 L('bad');h('b801000000')
 L('end');h('415d 415c 5b c3')
 L('key');a.b.extend(AUTH)
 L('record');a.b.extend(RECORD_VERIFY)
 return a.finish()
def state_loader():
 # Reuse P confined descriptor loader with exact deployment-ticket size and auth function.
 old_n,old_v=P.RECORD,P.record_verifier
 try:
  P.RECORD=TICKET;P.record_verifier=ticket_verify
  return P.loader(signed=True)
 finally:P.RECORD=old_n;P.record_verifier=old_v
def elf(a,server=False):
 base=0x400000;header_size=64+7*56
 imports=[('init',b'sodium_init'),('verify',b'crypto_sign_verify_detached')]
 if server:imports.append(('sign',b'crypto_sign_detached'))
 names=b'\0libsodium.so.23\0'+b''.join(n+b'\0' for _,n in imports)
 L=a.label
 L('interp');a.b.extend(b'/lib64/ld-linux-x86-64.so.2\0')
 L('str');a.b.extend(names);L('sym');a.b.extend(bytes(24))
 for _,name in imports:a.b.extend(struct.pack('<IBBHQQ',names.index(name),18,0,0,0,0))
 L('hash');a.b.extend(struct.pack('<'+'I'*(4+len(imports)),1,len(imports)+1,1,0,*range(2,len(imports)+1),0))
 L('rela');rela=24*len(imports);rw=(len(a.b)+rela+4095)&~4095
 for i in range(1,len(imports)+1):a.b.extend(struct.pack('<QQq',base+rw+8*(i-1),(i<<32)|6,0))
 a.b.extend(bytes(rw-len(a.b)))
 for k,_ in imports:L(k);a.b.extend(bytes(8))
 L('dyn');at=lambda n:base+a.labels[n]
 for tag,val in [(1,1),(4,at('hash')),(5,at('str')),(6,at('sym')),(10,len(names)),(11,24),(7,at('rela')),(8,rela),(9,24),(0,0)]:a.b.extend(struct.pack('<QQ',tag,val))
 d=8*len(imports);rwsize=d+160
 header=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01',2,62,1,at('entry'),64,0,0,64,56,7,0,0,0)
 for t,f,o,n,al in [(6,4,64,392,8),(3,4,a.labels['interp'],28,1),(1,5,0,rw,4096),(1,6,rw,rwsize,4096),(2,6,rw+d,160,8),(0x6474e552,4,rw,rwsize,1),(0x6474e551,6,0,0,16)]:header+=struct.pack('<IIQQQQQQ',t,f,o,base+o,base+o,n,n,al)
 assert len(header)==header_size;a.b[:header_size]=header
 return a.finish()
def common(a):
 h,L,j=a.h,a.label,a.rel
 # parse fd string RDI (valid >=3).
 P.fd_helpers(a)
 # Reset inherited SIGALRM disposition and unblock it, then arm 5-second process deadline.
 L('deadline');h('4883ec28 31c0 48890424 4889442408 4889442410 4889442418')
 h('b80d000000 bf0e000000 4889e6 31d2 41ba08000000 0f05 4885c0');j('0f85','deadline.bad')
 h('48c7042400200000 b80e000000 bf01000000 4889e6 31d2 41ba08000000 0f05 4885c0');j('0f85','deadline.bad')
 h('b825000000 bf05000000 0f05 31c0');j('e9','deadline.end')
 L('deadline.bad');h('b801000000')
 L('deadline.end');h('4883c428 c3')
 L('dep');h('807f0100');j('0f85','dep.bad')
 h('803f61');j('0f84','dep.a');h('803f62');j('0f85','dep.bad')
 j('488d05','dep.B');h('c3')
 L('dep.a');j('488d05','dep.A');h('c3')
 L('dep.bad');h('31c0 c3')
 L('dep.A');a.b.extend(b'PZ-DEPLOYMENT-A!')
 L('dep.B');a.b.extend(b'PZ-DEPLOYMENT-B!')
 L('server.pub');a.b.extend(SERVER)
 L('ticket.verify');a.b.extend(ticket_verify())
 L('record.verify');a.b.extend(RECORD_VERIFY)
 # read exactly len, then require EOF. used on one-request half-closed streams/secret stdin.
 L('read.eof');j('e8','read.full');h('85c0');j('0f85','io.bad')
 h('4883ec08 4889e6 ba01000000')
 L('read.tail');h('31c0 0f05 4883f8fc');j('0f84','read.tail')
 h('4883c408 4885c0');j('0f85','io.bad');h('31c0 c3')
 L('read.full');h('4885d2');j('0f84','io.good')
 L('read.loop');h('31c0 0f05 4883f8fc');j('0f84','read.loop')
 h('4885c0');j('0f8e','io.bad');h('4801c6 4829c2');j('0f85','read.loop');h('31c0 c3')
 L('write.full');h('4885d2');j('0f84','io.good')
 L('write.loop');h('b801000000 0f05 4883f8fc');j('0f84','write.loop')
 h('4885c0');j('0f8e','io.bad');h('4801c6 4829c2');j('0f85','write.loop')
 L('io.good');h('31c0 c3')
 L('io.bad');h('b801000000 c3')
def client():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
 a.b.extend(bytes(456));L('entry');h('4889e3 48833b04');nz('args')
 j('ff15','init');h('85c0');j('0f88','fail')
 h('488b7b10');call('parse.fd');h('85c0');j('0f88','args');h('4189c5')
 h('488b7b18');call('dep');h('4885c0');z('args');h('4989c6')
 h('488b4320 80780100');nz('args');h('0fb628 83fd71');z('setup');h('83fd61');nz('args')
 L('setup');h('4881ec00500000 4989e4 4d8dbc2400200000')
 # 5-second absolute process timeout; default SIGALRM behavior.
 call('deadline');h('85c0');nz('fail')
 h('83fd71');nz('advance')
 h('4c89e7 31c0 b9'+imm(TICKET)+' fc f3aa')
 h('48b8'+b'PZANCQ01'.hex()+' 49890424 4c89f6 498d7c2408 b910000000 fc f3a4');j('e9','nonce')
 L('advance');h('31ff 4c89e6 ba'+imm(TICKET));call('read.eof');h('85c0');nz('fail')
 h('4c89e7 be'+imm(TICKET));j('488b15','verify');call('ticket.verify');h('85c0');nz('fail')
 h('498d7c2408 4c89f6 b910000000 fc f3a6');nz('fail')
 L('nonce');h('b83e010000 498dbc24'+imm(TICKET)+' be20000000 31d2 0f05 4883f8fc');z('nonce');h('4883f820');nz('fail')
 h('4489ef 4c89e6 ba'+imm(WIRE));call('write.full');h('85c0');nz('fail')
 h('b830000000 4489ef be01000000 0f05 4885c0');nz('fail')
 h('4489ef 4c89fe ba'+imm(WIRE));call('read.eof');h('85c0');nz('fail')
 # Exact signed context checks; pinned response key.
 h('48b8'+b'PZANCR01'.hex()+' 493907');nz('fail')
 h('498d7f08 4c89f6 b910000000 fc f3a6');nz('fail')
 h('498d7f18 498db424'+imm(TICKET)+' b920000000 fc f3a6');nz('fail')
 h('498dbf'+imm(RESP)+' 4c89fe ba'+imm(RESP));j('488d0d','server.pub');j('ff15','verify');h('85c0');nz('fail')
 h('498b4738 4883f802');j('0f87','fail');z('empty')
 h('4883f801');nz('status.ok');h('83fd71');z('fail');L('status.ok')
 h('498d7f40 be'+imm(REC));j('488b15','verify');call('record.verify');h('85c0');nz('fail')
 # Successful advance must bind exact submitted record. Conflict returns verified current record.
 h('49837f3800');nz('out');h('83fd61');nz('out')
 h('498d7f40 498d742420 b9'+imm(REC)+' fc f3a6');nz('fail')
 L('out');h('bf01000000 498d7740 ba'+imm(REC));call('write.full');h('85c0');nz('fail')
 h('31ff 49837f3800');z('exit');h('bf03000000');j('e9','exit')
 L('empty');h('498d7f40 31c0 b9'+imm(REC)+' fc f3ae');nz('fail');h('bf02000000');j('e9','exit')
 L('args');h('bf01000000');j('e9','exit')
 L('fail');h('bf04000000')
 L('exit');h('b83c000000 0f05 0f0b')
 common(a)
 return elf(a)
def authority(probe=0):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
 a.b.extend(bytes(456));L('entry');h('4889e3 48833b04');nz('args')
 j('ff15','init');h('85c0');j('0f88','fail')
 h('488b7b10');call('parse.fd');h('85c0');j('0f88','args');h('4189c5')
 h('488b7b18');call('parse.fd');h('85c0');j('0f88','args')
 h('89c7');j('488d35','dot');h('b801010000 ba00000900 4531d2 0f05 4885c0');j('0f88','fail');h('4189c6')
 h('488b7b20');call('dep');h('4885c0');z('args')
 h('4881ec00500000 4989e4 4d8dbc2400200000 4989842400410000')
 call('deadline');h('85c0');nz('fail')
 # get exact key material from stdin, compare public half against pin.
 h('31ff 498db42400400000 ba40000000');call('read.eof');h('85c0');nz('fail')
 h('498dbc2420400000');j('488d35','server.pub');h('b920000000 fc f3a6');nz('fail')
 # exact request stream + half close before locking or state mutation.
 h('4489ef 4c89e6 ba'+imm(WIRE));call('read.eof');h('85c0');nz('fail')
 h('48b8'+b'PZANCQ01'.hex()+' 49390424');nz('fail')
 h('498d7c2408 498bb42400410000 b910000000 fc f3a6');nz('fail')
 h('498b442418 4883f801');j('0f87','fail');z('validate.advance')
 h('498d7c2420 31c0 b9'+imm(TICKET-32)+' fc f3ae');nz('fail');j('e9','lock')
 L('validate.advance');h('4c89e7 be'+imm(TICKET));j('488b15','verify');call('ticket.verify');h('85c0');nz('fail')
 L('lock');h('b805000000 4489f7 498db42400420000 0f05 4885c0');nz('fail')
 h('4181bc2418420000c0410000');nz('fail')
 h('b86b000000 0f05 413b84241c420000');nz('fail')
 h('b849000000 4489f7 be06000000 0f05 4885c0');nz('fail')
 # Read authenticated current ticket or exact ENOENT; reject cross-deployment state.
 h('31ed');j('488d35','active');h('b806010000 4489f7 498d942400420000 41ba00010000 0f05 4883f8fe');z('current')
 h('4885c0');nz('fail');h('4489f7');j('488d35','active');j('488b15','verify');call('state.loader');h('4885c0');z('fail');h('4889c5')
 h('488d7d08 498bb42400410000 b910000000 fc f3a6');nz('fail')
 L('current');h('49837c241801');nz('query')
 # Sequence at ticket+40, old minor at +48, new at +52. Check exact next and from.
 h('4885ed');z('initial')
 h('488b4528 4883c001');j('0f82','conflict');h('4939442428');nz('conflict')
 h('8b4534 413b442430');nz('conflict');j('e9','stage.prepare')
 L('initial');h('49837c242801');nz('conflict')
 L('stage.prepare');j('488d35','stage');h('b807010000 4489f7 31d2 0f05 4885c0');z('stage.open')
 h('4883f8fe');nz('fail')
 L('stage.open');j('488d35','stage');h('b801010000 4489f7 bac1000a00 41ba80010000 0f05 4885c0');j('0f88','fail')
 h('89c3 89df 4c89e6 ba'+imm(TICKET));call('write.full');h('85c0');nz('stage.fail')
 h('b84a000000 89df 0f05 4885c0');nz('stage.fail')
 h('b803000000 89df 0f05 4885c0');nz('stage.closed.fail')
 if probe==1:h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('stage.closed.fail')
 h('4489f7');j('488d35','stage');j('488b15','verify');call('state.loader');h('4885c0');z('stage.closed.fail')
 h('4889c7 4c89e6 b9'+imm(TICKET)+' fc f3a6');nz('stage.closed.fail')
 j('488d35','stage');j('4c8d15','active');h('b83c010000 4489f7 4489f2 4531c0 4885ed');nz('rename');h('41b801000000')
 L('rename');h('0f05 4885c0');nz('stage.closed.fail')
 h('b84a000000 4489f7 0f05 4885c0');nz('fail')
 if probe==2:h('b827000000 0f05 89c7 be13000000 b83e000000 0f05 4885c0');nz('fail')
 h('4c89e5');j('e9','query')
 L('stage.fail');h('b803000000 89df 0f05')
 L('stage.closed.fail');j('488d35','stage');h('b807010000 4489f7 31d2 0f05');j('e9','fail')
 # status 0=current/success, 1=conflict with current, 2=absent (also conflict on empty).
 L('conflict');h('bb01000000');j('e9','response')
 L('query');h('31db')
 L('response');h('4885ed');nz('has');h('bb02000000')
 L('has');h('4c89ff 31c0 b9'+imm(WIRE)+' fc f3aa')
 h('48b8'+b'PZANCR01'.hex()+' 498907 498d7f08 498bb42400410000 b910000000 fc f3a4')
 h('498d7f18 498db424'+imm(TICKET)+' b920000000 fc f3a4 49895f38')
 h('4885ed');z('sign.reply');h('498d7f40 488d7520 b9'+imm(REC)+' fc f3a4')
 L('sign.reply');h('498dbf'+imm(RESP)+' 31f6 4c89fa b9'+imm(RESP)+' 4d8d842400400000');j('ff15','sign');h('85c0');nz('fail')
 h('4489ef 4c89fe ba'+imm(WIRE));call('write.full');h('85c0');nz('fail')
 h('b830000000 4489ef be01000000 0f05 4885c0');nz('fail')
 h('31ff');j('e9','exit')
 L('args');h('bf01000000');j('e9','exit')
 L('fail');h('bf04000000')
 L('exit');h('b83c000000 0f05 0f0b')
 L('dot');a.b.extend(b'.\0');L('active');a.b.extend(b'active.pkg\0');L('stage');a.b.extend(b'stage.pkg\0')
 L('state.loader');a.b.extend(state_loader())
 common(a)
 return elf(a,True)
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
 for name,raw in [('client',client()),('authority',authority()),('authority-before',authority(1)),('authority-after',authority(2))]:
  p=out/name;p.write_bytes(raw);p.chmod(0o755);(out/(name+'.hex')).write_text(raw.hex(' ')+'\n');print(name,len(raw),hashlib.sha256(raw).hexdigest())
