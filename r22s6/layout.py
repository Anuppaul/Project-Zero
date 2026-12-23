"""Literal x86-64 supervisor and frozen Q worker path; Python ELF/rel32 packing only."""
import pathlib,sys,hashlib,importlib.util
R=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('q_layout',R.parent/'r22q/layout.py')
Q=importlib.util.module_from_spec(spec);spec.loader.exec_module(Q)
Image,imm,REC,TICKET,WIRE,RESP=Q.Image,Q.imm,Q.REC,Q.TICKET,Q.WIRE,Q.RESP
common,elf,state_loader=Q.common,Q.elf,Q.state_loader
def service(handoff=False,checkpoint=None):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t);call=lambda t:j('e8',t)
 # parent state offsets, disjoint from Q worker locals
 LIST,ROOT,UID,SIG,CHILD,PIDFD,ACCEPT,PARENT=range(0x4400,0x4420,4)
 ADV_UID=0x4420;TIMER=0x4424;BROKER_PID=0x4428;BROKER_UID=0x442c;BROKER_GID=0x4430;BROKER_FD=0x4434;LIVEPOLL=0x44e0;ITS=0x44c0;POLL=0x4440;OPT=0x4460;LEN=0x4464;CRED=0x4470;MASK=0x4480;ACT=0x4490
 def load(off):h('418bbc24'+imm(off)) # edi
 def save(off):h('41898424'+imm(off)) # eax
 def addr(off):h('498db424'+imm(off)) # rsi
 def set32(off,val):h('41c78424'+imm(off)+imm(val))
 def close(off):load(off);h('b803000000 0f05')
 def pause(name,advance_only=False):
  # Compile-time test-only: self SIGSTOP, preserving registers/flags. No canonical hook bytes.
  if checkpoint!=name:return
  if advance_only:
   h('49837c241801');nz('pause.skip.'+name)
  h('9c 50 51 4153 57 56 b827000000 0f05 89c7 be13000000 b83e000000 0f05 5e 5f 415b 59 58 9d')
  if advance_only:L('pause.skip.'+name)
 a.b.extend(bytes(456));L('entry');h('4889e3 48833b'+('09' if handoff else '06'));nz('args')
 h('4881ec00500000 4989e4 4d8dbc2400200000')
 j('ff15','init');h('85c0');j('0f88','fail')
 h('488b7b10');call('parse.fd');h('85c0');j('0f88','args');save(LIST)
 h('488b7b18');call('parse.fd');h('85c0');j('0f88','args');save(ROOT)
 h('488b7b20');call('dep');h('4885c0');z('args');h('4989842400410000')
 h('488b7b28');call('parse.uid');h('83f8ff');z('args');save(UID)
 h('488b7b30');call('parse.uid');h('83f8ff');z('args');save(ADV_UID)
 if handoff:
  h('488b7b38');call('parse.uid');h('85c0');j('0f8e','args');save(BROKER_PID)
  h('488b7b40');call('parse.uid');h('83f8ff');z('args');save(BROKER_UID)
  h('488b7b48');call('parse.uid');h('83f8ff');z('args');save(BROKER_GID)
 # Require exclusively provisioned AF_UNIX listening stream, not a connected socket.
 for opt,val in ((39,1),(3,5 if handoff else 1),(30,0 if handoff else 1)):
  load(LIST);h('ba'+imm(opt));call('get.opt');h('83f8'+format(val,'02x'));nz('fail')
 if handoff:
  # Pin kernel credential of the broker's connected endpoint before reading the secret.
  set32(LEN,12);load(LIST);h('b837000000 be01000000 ba11000000 4d8d9424'+imm(CRED)+' 4d8d8424'+imm(LEN)+' 0f05 4885c0');nz('fail')
  h('4183bc24'+imm(LEN)+'0c');nz('fail')
  for off,expected in [(CRED,BROKER_PID),(CRED+4,BROKER_UID),(CRED+8,BROKER_GID)]:
   h('418b8424'+imm(off)+' 413b8424'+imm(expected));nz('fail')
  # SO_PEERPIDFD is socket-derived, not a fresh numeric pidfd_open lookup.
  load(LIST);h('ba4d000000');call('get.opt');h('85c0');j('0f88','fail');save(BROKER_FD)
  call('broker.alive');h('85c0');nz('fail')
  # setsockopt(SOL_SOCKET,SO_PASSCRED,1); subsequent messages carry sender credentials.
  set32(OPT,1);load(LIST);h('b836000000 be01000000 ba10000000 4d8d9424'+imm(OPT)+' 41b804000000 0f05 4885c0');nz('fail')
 load(ROOT);addr(0x4200);h('b805000000 0f05 4885c0');nz('fail')
 h('4181bc2418420000c0410000');nz('fail')
 h('b86b000000 0f05 413b84241c420000');nz('fail')
 # Nonblocking listener (accepted sockets blocking). Preserve previous file flags.
 load(LIST);h('b848000000 be03000000 0f05 4885c0');j('0f88','fail')
 h('89c2 81ca00080000');load(LIST);h('b848000000 be04000000 0f05 4885c0');nz('fail')
 # Disable core/process dumps, read and prove key once.
 h('b89d000000 bf04000000 31f6 31d2 4531d2 4531c0 0f05 4885c0');nz('fail')
 call('deadline');h('85c0');nz('fail')
 h('31ff 498db42400400000 ba40000000');call('read.eof');h('85c0');nz('fail')
 h('498dbc2420400000');j('488d35','server.pub');h('b920000000 fc f3a6');nz('fail')
 # Sign fixed public challenge and verify against pinned response public key.
 h('498dbc2400430000 31f6');j('488d15','proof');h('b908000000 4d8d842400400000');j('ff15','sign');h('85c0');nz('fail')
 h('498dbc2400430000');j('488d35','proof');h('ba08000000');j('488d0d','server.pub');j('ff15','verify');h('85c0');nz('fail')
 h('b825000000 31ff 0f05 b803000000 31ff 0f05')
 # Reset dispositions, block INT/TERM, use signalfd; reset CHLD to permit reaping.
 h('31c0 498d8c24'+imm(ACT)+' 488901 48894108 48894110 48894118')
 for sig in (2,15,17):
  h('b80d000000 bf'+imm(sig));addr(ACT);h('31d2 41ba08000000 0f05 4885c0');nz('fail')
 set32(MASK,0x4002);set32(MASK+4,0)
 h('b80e000000 31ff');addr(MASK);h('31d2 41ba08000000 0f05 4885c0');nz('fail')
 h('b821010000 bfffffffff');addr(MASK);h('ba08000000 41ba00080800 0f05 4885c0');j('0f88','fail');save(SIG)
 # timerfd_create(CLOCK_MONOTONIC, NONBLOCK|CLOEXEC); one timer per supervisor.
 h('b81b010000 bf01000000 be00080800 0f05 4885c0');j('0f88','fail');save(TIMER)
 h('b827000000 0f05');save(PARENT)
 L('listen')
 # poll [signalfd, listener]; signal has priority.
 load(SIG);h('4189bc24'+imm(POLL));set32(POLL+4,1)
 load(LIST);h('4189bc24'+imm(POLL+8));set32(POLL+12,1)
 if handoff:
  load(BROKER_FD);h('4189bc24'+imm(POLL+16));set32(POLL+20,1)
 h('b807000000 498dbc24'+imm(POLL)+' be'+imm(3 if handoff else 2)+' baffffffff 0f05 4883f8fc');z('listen')
 h('4885c0');j('0f88','fail')
 h('664183bc24'+imm(POLL+6)+'00');nz('shutdown')
 if handoff:
  h('664183bc24'+imm(POLL+22)+'00');nz('shutdown')
  h('6641f78424'+imm(POLL+14)+'0100');nz('handoff.recv')
  h('6641f78424'+imm(POLL+14)+'1000');nz('shutdown');j('e9','fail')
  L('handoff.recv')
  # msghdr 0x4500, iov 0x4540, control 0x4560 (56 bytes), marker 0x45a0.
  h('498dbc2400450000 31c0 b9c0000000 fc f3aa')
  h('498d8424a0450000 4989842440450000 49c784244845000001000000')
  h('498d842440450000 4989842410450000 49c784241845000001000000')
  h('498d842460450000 4989842420450000 49c784242845000038000000')
  load(LIST);h('b82f000000 498db42400450000 ba40000040 0f05 4883f8fc');z('listen')
  h('4883f8f5');z('listen');h('4885c0');j('0f88','fail')
  h('41898424a4450000')
  # Kernel emits SCM_CREDENTIALS first (28 bytes aligned to 32), then SCM_RIGHTS.
  h('4983bc242845000000');z('handoff.nofd')
  h('4983bc242845000020');z('listen') # credential-only packet, including zero-byte packet
  h('4983bc242845000038');nz('fail')
  h('4983bc24604500001c');nz('fail')
  h('4183bc246845000001');nz('fail');h('4183bc246c45000002');nz('fail')
  h('4183bc248845000001');nz('fail');h('4183bc248c45000001');nz('fail')
  h('4983bc248045000014');z('handoff.one')
  h('4983bc248045000018');nz('fail')
  # Close both visible descriptors; kernel drops truncated excess.
  h('b803000000 418bbc2494450000 0f05')
  h('b803000000 418bbc2490450000 0f05');j('e9','listen')
  L('handoff.nofd');h('4183bc24a445000000');z('shutdown');j('e9','listen')
  L('handoff.one');h('418b842490450000');save(ACCEPT)
  h('4183bc24a445000001');nz('deny')
  h('4180bc24a045000043');nz('deny')
  h('41f784243045000028000000');nz('deny') # MSG_TRUNC|MSG_CTRUNC
  for off,expected in [(0x4570,BROKER_PID),(0x4574,BROKER_UID),(0x4578,BROKER_GID)]:
   h('418b8424'+imm(off)+' 413b8424'+imm(expected));nz('deny')
  for opt,val in ((39,1),(3,1),(30,0)):
   load(ACCEPT);h('ba'+imm(opt));call('get.opt');h('83f8'+format(val,'02x'));nz('deny')
  # getpeername requires a connected stream, reject nonblocking description.
  set32(LEN,128);load(ACCEPT);h('b834000000 498db424c0450000 498d9424'+imm(LEN)+' 0f05 4885c0');nz('deny')
  load(ACCEPT);h('b848000000 be03000000 0f05 4885c0');j('0f88','deny')
  h('a900080000');nz('deny')
 else:
  h('664183bc24'+imm(POLL+14)+'01');nz('fail')
  load(LIST);h('b820010000 31f6 31d2 41ba00000800 0f05 4883f8fc');z('listen')
  h('4883f8f5');z('listen');h('4885c0');j('0f88','fail');save(ACCEPT)
 # SO_PEERCRED from kernel before any fork, not a peer-supplied field.
 set32(LEN,12);load(ACCEPT);h('b837000000 be01000000 ba11000000 4d8d9424'+imm(CRED)+' 4d8d8424'+imm(LEN)+' 0f05 4885c0');nz('deny')
 h('4183bc24'+imm(LEN)+'0c');nz('deny')
 h('418b8424'+imm(CRED+4)+' 413b8424'+imm(UID));z('peer.allowed')
 h('413b8424'+imm(ADV_UID));nz('deny')
 L('peer.allowed')
 if handoff:
  call('broker.alive');h('85c0');nz('shutdown')
 # Arm a one-shot absolute deadline BEFORE fork, not once per poll retry.
 for off in (ITS,ITS+4,ITS+8,ITS+12):set32(off,0)
 h('b8e4000000 bf01000000');addr(ITS+16);h('0f05 4885c0');nz('fail')
 h('49838424'+imm(ITS+16)+'06')
 load(TIMER);h('b81e010000 be01000000 498d9424'+imm(ITS)+' 4531d2 0f05 4885c0');nz('fail')
 h('b839000000 0f05 4885c0');z('worker');j('0f88','deny');save(CHILD)
 close(ACCEPT)
 load(CHILD);h('b8b2010000 31f6 0f05 4885c0');j('0f88','super.fail');save(PIDFD)
 L('wait.child')
 load(SIG);h('4189bc24'+imm(POLL));set32(POLL+4,1)
 load(PIDFD);h('4189bc24'+imm(POLL+8));set32(POLL+12,1)
 load(TIMER);h('4189bc24'+imm(POLL+16));set32(POLL+20,1)
 if handoff:
  load(BROKER_FD);h('4189bc24'+imm(POLL+24));set32(POLL+28,1)
 h('b807000000 498dbc24'+imm(POLL)+' be'+imm(4 if handoff else 3)+' baffffffff 0f05 4883f8fc');z('wait.child')
 h('4885c0');z('timeout');j('0f88','wait.fail')
 h('664183bc24'+imm(POLL+6)+'00');nz('stop.child')
 if handoff:
  h('664183bc24'+imm(POLL+30)+'00');nz('stop.child')
 h('6641f78424'+imm(POLL+22)+'0100');nz('timeout')
 h('6641f78424'+imm(POLL+14)+'0100');nz('reap')
 j('e9','wait.fail')
 L('reap');call('wait4');h('85c0');nz('wait.fail');close(PIDFD);j('e9','listen')
 L('timeout');call('kill.reap');h('85c0');nz('fail');close(PIDFD);j('e9','listen')
 L('stop.child');call('kill.reap');h('85c0');nz('fail');close(PIDFD);j('e9','shutdown')
 L('wait.fail');close(PIDFD)
 L('super.fail');call('kill.reap');j('e9','fail')
 L('deny');close(ACCEPT);j('e9','listen')
 L('shutdown');h('498dbc2400400000 31c0 b940000000 fc f3aa 31ff');j('e9','exit')
 L('worker')
 # Parent death protection, then independently open root directory to avoid shared flock.
 h('b89d000000 bf01000000 be09000000 31d2 4531d2 4531c0 0f05 4885c0');nz('fail')
 h('b86e000000 0f05 413b8424'+imm(PARENT));nz('fail')
 close(SIG);close(LIST);close(TIMER)
 load(ACCEPT);h('4189fd');load(ROOT);j('488d35','dot')
 h('b801010000 ba00000900 4531d2 0f05 4885c0');j('0f88','fail');h('4189c6')
 close(ROOT);call('deadline');h('85c0');nz('fail')
 # exact request stream + half close before locking or state mutation.
 h('4489ef 4c89e6 ba'+imm(WIRE));call('read.eof');h('85c0');nz('fail')
 if handoff:
  call('broker.alive');h('85c0');nz('fail')
 h('48b8'+b'PZANCQ01'.hex()+' 49390424');nz('fail')
 h('498d7c2408 498bb42400410000 b910000000 fc f3a6');nz('fail')
 h('498b442418 4883f801');j('0f87','fail');z('validate.advance')
 h('418b8424'+imm(CRED+4)+' 413b8424'+imm(UID));nz('fail')
 h('498d7c2420 31c0 b9'+imm(TICKET-32)+' fc f3ae');nz('fail');j('e9','lock')
 L('validate.advance');h('418b8424'+imm(CRED+4)+' 413b8424'+imm(ADV_UID));nz('fail')
 h('4c89e7 be'+imm(TICKET));j('488b15','verify');call('ticket.verify');h('85c0');nz('fail')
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
 L('stage.prepare')
 if handoff:
  call('broker.alive');h('85c0');nz('fail')
 j('488d35','stage');h('b807010000 4489f7 31d2 0f05 4885c0');z('stage.open')
 h('4883f8fe');nz('fail')
 L('stage.open');j('488d35','stage');h('b801010000 4489f7 bac1000a00 41ba80010000 0f05 4885c0');j('0f88','fail');pause('stage-open')
 h('89c3 89df 4c89e6 ba'+imm(TICKET));call('write.full');h('85c0');nz('stage.fail');pause('stage-written')
 h('b84a000000 89df 0f05 4885c0');nz('stage.fail')
 h('b803000000 89df 0f05 4885c0');nz('stage.closed.fail')
 h('4489f7');j('488d35','stage');j('488b15','verify');call('state.loader');h('4885c0');z('stage.closed.fail')
 h('4889c7 4c89e6 b9'+imm(TICKET)+' fc f3a6');nz('stage.closed.fail')
 pause('pre-rename-check')
 if handoff:
  call('broker.alive');h('85c0');nz('stage.closed.fail')
 pause('post-check-pre-rename')
 j('488d35','stage');j('4c8d15','active');h('b83c010000 4489f7 4489f2 4531c0 4885ed');nz('rename');h('41b801000000')
 L('rename');h('0f05 4885c0');nz('stage.closed.fail');pause('post-rename')
 h('b84a000000 4489f7 0f05 4885c0');nz('fail');pause('post-dir-sync')
 h('4c89e5');j('e9','query')
 L('stage.fail');h('b803000000 89df 0f05')
 L('stage.closed.fail');j('488d35','stage');h('b807010000 4489f7 31d2 0f05');j('e9','fail')
 # status 0=current/success, 1=conflict with current, 2=absent (also conflict on empty).
 L('conflict');h('bb01000000');j('e9','response')
 L('query');h('31db')
 L('response')
 if handoff:
  call('broker.alive');h('85c0');nz('fail')
 h('4885ed');nz('has');h('bb02000000')
 L('has');h('4c89ff 31c0 b9'+imm(WIRE)+' fc f3aa')
 h('48b8'+b'PZANCR01'.hex()+' 498907 498d7f08 498bb42400410000 b910000000 fc f3a4')
 h('498d7f18 498db424'+imm(TICKET)+' b920000000 fc f3a4 49895f38')
 h('4885ed');z('sign.reply');h('498d7f40 488d7520 b9'+imm(REC)+' fc f3a4')
 L('sign.reply');h('498dbf'+imm(RESP)+' 31f6 4c89fa b9'+imm(RESP)+' 4d8d842400400000');j('ff15','sign');h('85c0');nz('fail')
 pause('post-sign',True)
 if handoff:
  call('broker.alive');h('85c0');nz('fail')
 h('4489ef 4c89fe ba'+imm(WIRE));call('write.full');h('85c0');nz('fail');pause('post-write',True)
 h('b830000000 4489ef be01000000 0f05 4885c0');nz('fail')
 h('31ff');j('e9','exit')
 L('args');h('bf01000000');j('e9','exit')
 L('fail');h('bf04000000')
 L('exit');h('b83c000000 0f05 0f0b')
 L('wait4');load(CHILD);h('b83d000000 31f6 31d2 4531d2 0f05 4883f8fc');z('wait4')
 h('413b8424'+imm(CHILD));nz('wait.bad');h('31c0 c3')
 L('wait.bad');h('b801000000 c3')
 L('kill.reap');load(CHILD);h('b83e000000 be09000000 0f05');j('e9','wait4')
 L('get.opt');set32(LEN,4);h('b837000000 be01000000 4d8d9424'+imm(OPT)+' 4d8d8424'+imm(LEN)+' 0f05 4885c0');nz('opt.bad')
 h('4183bc24'+imm(LEN)+'04');nz('opt.bad');h('418b8424'+imm(OPT)+' c3')
 L('opt.bad');h('b8ffffffff c3')
 if handoff:
  # Any ready/error/hangup event or poll failure means no admission.
  L('broker.alive');load(BROKER_FD);h('4189bc24'+imm(LIVEPOLL));set32(LIVEPOLL+4,1)
  h('b807000000 498dbc24'+imm(LIVEPOLL)+' be01000000 31d2 0f05 4883f8fc');z('broker.alive')
  h('4885c0');z('broker.live');h('b801000000 c3')
  L('broker.live');h('31c0 c3')
 # Decimal 0..4294967294, no sign or whitespace.
 L('parse.uid');h('31c9 4531c0')
 L('uid.loop');h('0fb607 84c0');z('uid.end');h('83e830 83f809');j('0f87','uid.bad')
 h('4d6bc00a 4901c0 b8feffffff 4939c0');j('0f87','uid.bad')
 h('ffc1 83f90a');j('0f87','uid.bad');h('48ffc7');j('e9','uid.loop')
 L('uid.end');h('85c9');z('uid.bad');h('4489c0 c3')
 L('uid.bad');h('b8ffffffff c3')
 L('proof');a.b.extend(b'PZ-S1-OK')
 L('dot');a.b.extend(b'.\0');L('active');a.b.extend(b'active.pkg\0');L('stage');a.b.extend(b'stage.pkg\0')
 L('state.loader');a.b.extend(state_loader());common(a)
 return elf(a,True)
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R;out.mkdir(parents=True,exist_ok=True)
 for name,mode in [('authority-service',False),('authority-handoff',True)]:
  b=service(mode);p=out/name;p.write_bytes(b);p.chmod(0o755);(out/(name+'.hex')).write_text(b.hex(' ')+'\n');print(p.name,len(b),hashlib.sha256(b).hexdigest())
