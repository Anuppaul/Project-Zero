"""Literal native instructions; X11 wire records and component relocations are data packing."""
import sys,struct,hashlib,pathlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image
BASE=ROOT/'r28v/fixtures'
BASE_ELF_SHA='9dab48bb72bacda7c6112cc99cec1ec88a9bff868f442dc19ed4e7245b3e3308'
BASE_REQ_SHA='dfc9ff4b97ea2895e9d9ae6da80c8c808d72915979cec451c4009f76c32c2ca3'
CAT_PIN='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
def sha(b):return hashlib.sha256(b).hexdigest()
def u(*v):return struct.pack('<'+'I'*len(v),*v)
def request(op,minor,body):
 assert len(body)%4==0
 return struct.pack('<BBH',op,minor,1+len(body)//4)+body
def pad(b):return b+b'\0'*((-len(b))%4)
def export_helpers(a):
 h,L,j=a.h,a.label,a.rel
 # EAX=positive syscall result, EDX=previous count. EAX=-1 on invalid.
 L('export.advance');h('83fa15');j('0f87','export.advance.bad');h('85c0');j('0f8e','export.advance.bad');h('01d0 83f815');j('0f87','export.advance.bad');h('c3')
 L('export.advance.bad');h('b8ffffffff c3')
 # 0 bytes=retry permitted; 21=success; other=partial terminal latch.
 L('export.terminal');h('85c0');j('0f84','export.zero');h('83f815');j('0f84','export.full');h('b803000000 c3')
 L('export.zero');h('b802000000 c3')
 L('export.full');h('b801000000 c3')
def helper_caller():
 a=Image();h,L,j=a.h,a.label,a.rel
 h('4883ec20 4989e7')
 L('read.start');h('4531f6')
 L('read.more');h('31ff 4b8d3437 ba08000000 4c29f2 31c0 0f05 4885c0');j('0f88','bad');j('0f84','eof');h('4901c6 4983fe08');j('0f85','read.more')
 h('418b07 418b5704');j('e8','export.advance');h('41894708 418b4704');j('e8','export.terminal');h('4189470c bf01000000 498d7708 ba08000000 b801000000 0f05 4883f808');j('0f85','bad');j('e9','read.start')
 L('eof');h('4d85f6');j('0f85','bad');h('31ff');j('e9','exit')
 L('bad');h('bf03000000')
 L('exit');h('b83c000000 0f05 0f0b')
 export_helpers(a)
 return a.finish()
def caller():
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[];templates={}
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jb=lambda x:j('0f82',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 # r15 frame: frozen fd/window/GC/font/root/colors/status/counts, focus index 44, setup length 48, WM atoms 52/56, sequence 60, request-live 64, min key 68, count 72, keysyms/key 76, map sequence 80, pending 84, dirty 88, focus active 92; canvas x/y offsets 96/100, geometry supported 104, path sockaddr length 108 (zero means borrowed fd).
 # deadlines qword +0x800 operation, +0x808 startup, +0x810 mapping, +0x818 heartbeat, +0x820 next heartbeat, +0x858 draw; +0x828 wait deadline, +0x830 pollfd, +0x838 clock, +0x848 ping sequence, +0x850 connect error/length, +0x860 poll timespec, +0x870 signal mask.
 # scratch +0x100; event +0x200; cookie +0x300; setup reply +0x1000 (<=16384).
 h('fc 48833c2402');nz('usage');h('488b742410 4881ec00500000 4989e7')
 h('4c89ff 31c0 b900020000 f348ab') # initialize first 4096 bytes
 # ignore SIGPIPE for both socket and stdout errors
 h('49c7878000000001000000 bf0d000000 498db780000000 31d2 41ba08000000');sc(13);h('4885c0');neg('io')
 # Signal handler exits directly; SA_RESTORER with a valid rt_sigreturn stub.
 j('488d05','cancel');h('49898780000000 49c7878800000000000004');j('488d05','restorer');h('49898790000000')
 for signum in (2,15):
  h('bf'+u(signum).hex()+' 498db780000000 31d2 41ba08000000');sc(13);h('4885c0');neg('io')
 # Unblock SIGINT/SIGTERM in this native process; preserve all other mask bits.
 h('49c7877008000002400000 bf01000000 498db770080000 31d2 41ba08000000');sc(14);h('4885c0');neg('io')
 # fd selector: arg original pointer was in rsi but sigaction clobbered; recover from original stack.
 h('498bb710500000 66813e6664');nz('unix');h('807e0200');nz('usage');h('41c70703000000');go('cookie')
 L('unix');h('803e2f');nz('usage')
 # sockaddr_un +0x400, family AF_UNIX, pathname NUL <=107. Original argument via rsi.
 h('6641c787000400000100 498dbf02040000 31c9')
 L('path');h('8a040e 88040f 84c0');z('path.done');h('ffc1 83f96b');ja('usage');go('path')
 L('path.done');h('83c103 41894f6c') # exact sockaddr length family + pathname + NUL; no connect before cookie framing
 L('cookie');h('4531f6');call('deadline3');h('49898700080000')
 L('cookie.read');h('31ff be01000000 498b9700080000');call('waitio');h('85c0');z('timeout');h('ba11000000 4c29f2');z('usage');h('31ff 4b8db43700030000');svc(1);h('4885c0');neg('io');z('cookie.done');h('4901c6');go('cookie.read')
 L('cookie.done');h('4d85f6');z('cookie.valid');h('4983fe10');nz('usage')
 L('cookie.valid');h('49c7870008000000000000 41837f6c00');z('socket.check')
 # Native AF_UNIX filesystem socket. SOCK_NONBLOCK|SOCK_CLOEXEC, exact sockaddr length.
 h('bf01000000 be01080800 31d2');sc(41);h('4885c0');neg('io')
 h('418907 89c7 498db700040000 418b576c');sc(42);h('4885c0');z('socket.check')
 # EINPROGRESS: bounded poll and SO_ERROR; AF_UNIX EAGAIN/backlog fail closed, no retry.
 h('4883f88d');nz('io');call('deadline3');h('4889c2 418b3f be04000000');call('waitio');h('85c0');z('timeout')
 h('41c7875408000004000000 418b3f be01000000 ba04000000 4d8d9750080000 4d8d8754080000');sc(55);h('4885c0');nz('io')
 h('4183bf5408000004');nz('io');h('4183bf5008000000');nz('io')
 # Reject nonstream, unconnected, foreign-family and nonblocking descriptors before any write.
 # getsockopt(SOL_SOCKET,SO_TYPE) scratch optval +0x700, optlen +0x704.
 L('socket.check');h('41c7870407000004000000 418b3f be01000000 ba03000000 4d8d9700070000 4d8d8704070000');sc(55);h('4885c0');nz('io')
 h('4183bf0407000004');nz('io');h('4183bf0007000001');nz('io')
 # getpeername: 128-byte sockaddr_storage and bounded returned length.
 h('41c7871007000080000000 418b3f 498db720070000 498d9710070000');sc(52);h('4885c0');nz('io')
 h('418b8710070000 83f802');jb('io');h('3d80000000');ja('io')
 h('410fb78720070000')
 for family in (1,2,10):
  h('83f8'+f'{family:02x}');z('socket.family.ok')
 go('io')
 L('socket.family.ok');h('41837f6c00');nz('socket.ready');h('418b3f be03000000 31d2');sc(72);h('4885c0');neg('io');h('a900080000');nz('io')
 L('socket.ready');call('deadline5');h('49898708080000 4d85f6');z('noauth')
 # setup auth header + name (padded), then secret; scratch +0x100.
 j('488d35','auth');h('498dbf00010000 b920000000 f3a4 498db700030000 b910000000 f3a4 498db700010000 ba30000000');call('send')
 # Successful setup write: erase both raw cookie copies (process-local memory only).
 h('31c0 49898700030000 49898708030000 49898720010000 49898728010000');go('setup')
 L('noauth');j('488d35','noauth.data');h('ba0c000000');call('send')
 L('setup');h('498db700020000 ba08000000');call('readexact');h('4180bf0002000001');nz('io');h('664183bf020200000b');nz('io')
 h('410fb79706020000 c1e202 83fa20');jb('io');h('81fa00400000');ja('io');h('41895730 498db700100000');call('readexact')
 # root offset = 32+aligned vendor len+8*pixmap formats; root must have 40 bytes, roots>=1.
 h('4180bf1410000000');z('io');h('410fb78710100000 83c003 83e0fc 410fb69715100000 8d44d020 89c2 83c228 413b5730');ja('io')
 h('498db40700100000 8b06 41894710 8b4608 41894714 8b460c 41894718')
 h('418b8708100000 83e003 83f803');nz('io');h('418b8704100000 a903000000');nz('io')
 h('89c2 83ca01 41895704 89c2 83ca02 41895708 83c803 4189470c')
 # Save core min/max keycodes before setup buffer is reused. Count 1..248.
 h('410fb6871a100000 83f808');jb('io');h('41894744 410fb6971b100000 39c2');jb('io')
 h('29c2 ffc2 41895748 41c7474001000000')
 # template copy to scratch, with native ID substitutions.
 def translate(coords):
  # Signed wire coordinates are safe for bounded dimensions; all offsets nonnegative.
  for off in coords:
   h('418b4760 66410187'+u(0x100+off).hex()+' 418b4764 66410187'+u(0x102+off).hex())
 def emit(label,data,patches,coords=()):
  templates[label]=data;j('488d35','t.'+label);h('498dbf00010000 b9'+u(len(data)).hex()+' f3a4')
  for dst,src in patches:
   h('418b47'+f'{src:02x}'+' 418987'+u(0x100+dst).hex())
  translate(coords)
  h('498db700010000 ba'+u(len(data)).hex());call('send')
 # Intern protocol atoms before creating any window. Replies are checked.
 for name,off in [('WM_PROTOCOLS',0x34),('WM_DELETE_WINDOW',0x38)]:
  atom=name.encode();emit('atom.'+name,request(16,0,struct.pack('<HH',len(atom),0)+pad(atom)),[])
  call('atom.reply');h('418947'+f'{off:02x}')
 h('418b4734 413b4738');z('io')
 emit('window',request(1,0,struct.pack('<IIhhHHHHII',0,0,20,20,540,360,0,1,0,0x802)+u(0,0x228005)),[(4,4),(8,16),(32,20)])
 emit('protocols',request(18,0,u(0,0,4)+bytes([32,0,0,0])+u(1,0)),[(4,4),(8,0x34),(24,0x38)])
 # ICCCM predefined WM_NORMAL_HINTS=40, WM_SIZE_HINTS=41, PMinSize=16.
 emit('normal.hints',request(18,0,u(0,40,41)+bytes([32,0,0,0])+u(18,16,0,0,0,0,540,360,0,0,0,0,0,0,0,0,0,0,0)),[(4,4)])
 h('41c7476801000000') # requested initial geometry supported until actual configure
 # ICCCM WM_HINTS, InputHint true. No native focus stealing.
 emit('hints',request(18,0,u(0,35,35)+bytes([32,0,0,0])+u(9,1,1,0,0,0,0,0,0,0)),[(4,4)])
 title=b'Inventory Tally'
 emit('title',request(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
 emit('font',request(45,0,u(0)+struct.pack('<HH',5,0)+pad(b'fixed')),[(4,12)])
 emit('gc',request(55,0,u(0,0,0x400c,0,0,0)),[(4,8),(8,4),(16,24),(20,20),(24,12)])
 emit('map',request(8,0,u(0)),[(4,4)]);call('map.request')
 # Event loop. 32-byte fixed core events only; error/reply or generic event fail closed.
 L('event');call('active.limit');h('4885c0');z('event.check.ping');h('4889c3');call('now');h('4839d8');j('0f83','timeout')
 L('event.check.ping');h('498b9f20080000 4885db');z('event.wait.limit');call('now');h('4839d8');jb('event.wait.limit')
 # Send periodic GetInputFocus only if no outstanding ping; clear next due.
 h('49c7872008000000000000 41c787000100002b000100 498db700010000 ba04000000');call('send')
 h('418b473c 41898748080000');call('deadline3');h('49898718080000')
 L('event.wait.limit');call('active.limit');h('498b9720080000 4885d2');z('event.wait.active')
 h('4885c0');z('event.wait.next');h('4839d0');jb('event.wait.active')
 L('event.wait.next');h('4889d0')
 L('event.wait.active');h('4885c0');z('io');h('4889c2 418b3f be01000000');call('waitio');h('85c0');z('event')
 # Idle is not an error. Once first byte arrives, the remaining 31 bytes are bounded.
 h('418b3f 498db700020000 ba01000000 41ba40000000 4531c0 4531c9');sc(45)
 h('4883f801');z('event.tail');h('4883f8fc');z('event');h('4883f8f5');z('event');go('io')
 L('event.tail');h('498db701020000 ba1f000000');call('readexact')
 h('410fb68700020000 83e07f')
 for ev,name in [(12,'expose'),(4,'button'),(2,'key'),(9,'focus.in'),(10,'focus.out'),(17,'destroy'),(22,'configure'),(33,'client'),(34,'mapping'),(1,'map.reply'),(0,'io'),(35,'io')]:
  h('83f8'+f'{ev:02x}');z(name)
 go('event')
 L('expose');h('418b8704020000 413b4704');nz('event');h('664183bf1002000000');nz('event');call('draw');go('event')
 # ConfigureNotify: server-generated own window only, unsigned width/height.
 L('configure');h('4180bf0002000080');j('0f83','event')
 h('418b8708020000 413b4704');nz('event')
 h('410fb78714020000 410fb79716020000')
 h('3d1c020000');jb('geometry.bad');h('3dff7f0000');ja('geometry.bad')
 h('81fa68010000');jb('geometry.bad');h('81faff7f0000');ja('geometry.bad')
 h('2d1c020000 d1e8 81ea68010000 d1ea')
 # Move-only events recompute the same offsets; no state changes.
 h('41894760 41895764 41c7476801000000');go('geometry.draw')
 L('geometry.bad');h('41c7476000000000 41c7476400000000 41c7476800000000')
 L('geometry.draw');call('draw');go('event')
 L('destroy');h('418b8708020000 413b4704');z('quit');go('event')
 L('client');h('4180bf0102000020');nz('event');h('418b8704020000 413b4704');nz('event')
 h('418b8708020000 413b4734');nz('event');h('418b870c020000 413b4738');z('quit');go('event')
 for n,val in [('focus.in',1),('focus.out',0)]:
  L(n);h('418b8704020000 413b4704');nz('event');h('41c7475c'+u(val).hex());call('draw');go('event')
 # MappingNotify request 1 updates core keyboard map; pending keys ignored.
 L('mapping');h('4180bf0402000001');nz('event');h('41837f5400');z('map.refresh')
 h('41c7475801000000');go('event')
 L('map.refresh');call('map.request');go('event')
 L('map.reply');h('41837f5401');nz('ping.reply')
 h('410fb78702020000 410fb75750 39d0');nz('ping.reply')
 h('410fb68701020000 85c0');z('io');h('83f810');ja('io');h('4189474c 410faf4748 413b8704020000');nz('io')
 h('89c2 c1e202 498db700100000');call('readexact');h('41c7475400000000 49c7871008000000000000')
 h('4983bf0808000000');z('map.dirty')
 h('49c7870808000000000000');call('deadline5');h('49898720080000')
 L('map.dirty');h('41837f5800');z('event')
 h('41c7475800000000');call('map.request');go('event')
 L('ping.reply');h('4983bf1808000000');z('io')
 h('410fb78702020000 410fb79748080000 39d0');nz('io')
 h('4183bf0402000000');nz('io');h('4180bf0102000002');ja('io')
 h('49c7871808000000000000');call('deadline5');h('49898720080000');go('event')
 # Actual focused KeyPress only. Shift is the bulk/reverse modifier;
 # Lock/Mod2 permitted, Ctrl/Alt/Mod3/Mod4/Mod5 suppress actions.
 L('key');h('4180bf0002000080');j('0f83','event')
 h('41837f5c01');nz('event');h('41837f5400');nz('event')
 h('418b870c020000 413b4704');nz('event');h('6641f7871c020000ec00');nz('event')
 h('410fb68701020000 412b4744');jb('event');h('413b4748');j('0f83','event')
 h('410faf474c 418b848700100000') # base keysym from bounded key map
 h('3d1bff0000');z('quit')
 h('41837f6801');nz('event')
 h('3d09ff0000');z('key.tab');h('3d20fe0000');z('key.back')
 for sym in (0xff0d,0xff8d,0x20):
  h('3d'+u(sym).hex());z('key.activate')
 go('event')
 L('key.tab');h('6641f7871c0200000100');nz('key.back')
 h('4183472c01 41837f2c09');nz('key.redraw');h('41c7472c00000000');go('key.redraw')
 L('key.back');h('41836f2c01');j('0f83','key.redraw');h('41c7472c08000000')
 L('key.redraw');call('draw');go('event')
 L('key.activate');h('b901000000 6641f7871c0200000100');z('key.step');h('b910270000')
 L('key.step');h('418b472c')
 for i,name in enumerate(('minus0','plus0','minus1','plus1','minus2','plus2','reset','export','quit')):
  h('83f8'+f'{i:02x}');z(name)
 go('io')
 L('button');h('4180bf0002000080');j('0f83','event');h('41837f6801');nz('event');h('4180bf0102000001');nz('event');h('418b870c020000 413b4704');nz('event')
 h('410fbf8718020000 412b4760 410fbf971a020000 412b5764 b901000000 6641f7871c0200000100');z('step.ready');h('b910270000');L('step.ready')
 # coordinate hit boxes half-open. row button ranges [250,300),[410,460), y=[76/136/196,+36).
 for index,y in enumerate((76,136,196)):
  h('81fa'+u(y).hex());jb('row.next'+str(index));h('81fa'+u(y+36).hex());ja('row.next'+str(index));z('row.next'+str(index))
  h('3dfa000000');jb('event');h('3d2c010000');jb('minus'+str(index));h('3d9a010000');jb('event');h('3dcc010000');jb('plus'+str(index));go('event')
  L('row.next'+str(index))
 h('81fa18010000');jb('event');h('81fa44010000');ja('event');z('event')
 h('83f819');jb('event');h('3d96000000');jb('reset');h('3dc3000000');jb('event');h('3d4a010000');jb('export');h('3d7c010000');jb('event');h('3d03020000');jb('quit');go('event')
 for i in range(3):
  off=32+4*i;L('minus'+str(i));h('41c7472c'+u(2*i).hex());h('418b47'+f'{off:02x}'+' 29c8');j('0f83','minus.store'+str(i));h('31c0');L('minus.store'+str(i));h('418947'+f'{off:02x}');go('changed')
  L('plus'+str(i));h('41c7472c'+u(2*i+1).hex());h('418b47'+f'{off:02x}'+' 01c8 3d3f420f00');j('0f86','plus.store'+str(i));h('b83f420f00');L('plus.store'+str(i));h('418947'+f'{off:02x}');go('changed')
 # v1 known defect clears Packed twice; v2 corrects last displacement.
 L('reset');h('41c7472c06000000 41c7472000000000 41c7472400000000 41c7472800000000');go('changed')
 L('changed');h('41c7471c00000000');call('draw');go('event')
 L('export');h('41c7472c07000000 4183bf8008000000');nz('export.done')
 # Sink kind +878, progress +87c, permanent partial latch +880,
 # private pipe fds +884/+888, stat buffers +900/+a00.
 h('41c7877808000000000000 41c7877c08000000000000 41c78784080000ffffffff')
 for i,off in enumerate((0x500,0x507,0x50e)):
  h('418b47'+f'{32+4*i:02x}'+' 498dbf'+u(off).hex());call('decimal')
  h('41c687'+u(off+6).hex()+('0a' if i==2 else '2c'))
 call('deadline3');h('49898700080000')
 # Writable access and type. Never mutate borrowed descriptor flags.
 h('bf01000000 be03000000 31d2');sc(72);h('4885c0');neg('export.finish')
 h('83e003 83f801');jb('export.finish');h('83f802');ja('export.finish')
 h('bf01000000 498db700090000');sc(5);h('4885c0');nz('export.finish')
 h('418b8718090000 2500f00000 3d00100000');z('export.pipe')
 h('3d00c00000');nz('export.finish')
 # Reject aliases of display transport; socket must be a connected stream.
 h('418b3f 498db7000a0000');sc(5);h('4885c0');nz('export.finish')
 h('498b8700090000 493b87000a0000');nz('export.socket.type')
 h('498b8708090000 493b87080a0000');z('export.finish')
 L('export.socket.type')
 h('41c7870407000004000000 bf01000000 be01000000 ba03000000 4d8d9700070000 4d8d8704070000');sc(55);h('4885c0');nz('export.finish')
 h('4183bf0407000004');nz('export.finish');h('4183bf0007000001');nz('export.finish')
 h('41c7871007000080000000 bf01000000 498db720070000 498d9710070000');sc(52);h('4885c0');nz('export.finish')
 h('418b8710070000 83f802');jb('export.finish');h('3d80000000');ja('export.finish')
 h('410fb78720070000')
 for family in (1,2,10):
  h('83f8'+f'{family:02x}');z('export.stream')
 go('export.finish')
 L('export.stream');h('41c7877808000002000000');go('export.loop')
 L('export.pipe')
 h('498dbf84080000 be00080800');sc(293);h('4885c0');nz('export.finish')
 # Private nonblocking staging pipe: one 21-byte row fits in an empty pipe.
 h('418bbf88080000 498db700050000 ba15000000');sc(1);h('4883f815');nz('export.pipe.bad')
 h('418bbf88080000');sc(3);h('41c7877808000001000000');go('export.loop')
 L('export.pipe.bad');h('418bbf88080000');sc(3);go('export.finish')
 L('export.loop');call('active.limit');h('4889c2 bf01000000 be04000000');call('waitio');h('85c0');z('export.finish')
 h('418b977c080000 4183bf7808000001');nz('export.send')
 # splice(private read, NULL, stdout, NULL, remaining, SPLICE_F_NONBLOCK)
 h('418bbf84080000 31f6 41b815000000 4129d0 ba01000000 4531d2 41b902000000');sc(275);go('export.result')
 L('export.send')
 h('498db41700050000 b815000000 29d0 89c2 bf01000000 41ba40400000 4531c0 4531c9');sc(44)
 L('export.result');h('4883f8fc');z('export.loop');h('4883f8f5');z('export.loop')
 h('418b977c080000');call('export.advance');h('85c0');neg('export.finish')
 h('4189877c080000 83f815');nz('export.loop')
 L('export.finish')
 h('418bbf84080000 85ff');neg('export.no.close');sc(3)
 L('export.no.close');h('49c7870008000000000000 418b877c080000');call('export.terminal')
 h('4189471c 83f803');nz('export.deadline');h('418b877c080000 41898780080000')
 L('export.deadline');call('active.limit');h('4885c0');z('export.done');h('4889c3');call('now');h('4839d8');j('0f83','timeout')
 L('export.done');call('draw');go('event')
 L('quit');h('31ff');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000');go('exit')
 L('timeout');h('bf04000000');go('exit')
 L('cancel');h('81c780000000');go('exit')
 L('restorer');sc(15);h('0f0b')
 L('exit');sc(60);h('0f0b')
 # send exact on display descriptor; read exact bounded via repeated read_some.
 L('send');h('4155 4156 4989f5 4989d6');call('deadline3');h('49898700080000')
 # Bound reply sequence window while either reply is outstanding.
 for dl,seq,label in [(0x810,0x50,'seq.map.ok'),(0x818,0x848,'seq.ping.ok')]:
  h('4983bf'+u(dl).hex()+'00');z(label)
  h('418b473c 412b87'+u(seq).hex()+' 3dfeff0000');j('0f83','io');L(label)
 L('send.loop');call('active.limit');h('4889c2 418b3f be04000000');call('waitio');h('85c0');z('timeout')
 h('418b3f 4c89ee 4c89f2 41ba40400000 4531c0 4531c9');sc(44)
 h('4883f8fc');z('send.loop');h('4883f8f5');z('send.loop');h('4885c0');j('0f8e','io')
 h('4901c5 4929c6');nz('send.loop')
 h('49c7870008000000000000 415e 415d 41837f4000');z('send.done');h('41ff473c');L('send.done');h('c3')
 # Atom replies before map; consume only fixed MappingNotify if interleaved.
 L('atom.reply');h('498db700020000 ba20000000');call('readexact')
 h('4180bf0002000022');z('atom.reply')
 h('4180bf0002000001');nz('io');h('410fb78702020000 410fb7573c 39d0');nz('io')
 h('4183bf0402000000');nz('io');h('418b8708020000 85c0');z('io');h('c3')
 L('map.request');h('41c7870001000065000200 41c7870401000000000000 418b4744 41888704010000 418b4748 41888705010000')
 h('498db700010000 ba08000000');call('send');h('418b473c 41894750 41c7475401000000');call('deadline3');h('49898710080000 c3')
 L('readexact');h('4155 4156 4989f5 4989d6');call('deadline3');h('49898700080000')
 L('read.loop');call('active.limit');h('4889c2 418b3f be01000000');call('waitio');h('85c0');z('timeout')
 h('418b3f 4c89ee 4c89f2 41ba40000000 4531c0 4531c9');sc(45)
 h('4883f8fc');z('read.loop');h('4883f8f5');z('read.loop');h('4885c0');j('0f8e','io')
 h('4901c5 4929c6');nz('read.loop');h('49c7870008000000000000 415e 415d c3')
 # Absolute CLOCK_MONOTONIC ns and deadlines. No reset on transfer progress.
 L('now');h('bf01000000 498db738080000');sc(228);h('4885c0');nz('io')
 h('498b8738080000 4869c000ca9a3b');j('0f80','io');h('49038740080000');j('0f80','io');h('4885c0');neg('io');h('c3')
 L('deadline3');call('now');h('ba005ed0b2 4801d0');j('0f80','io');h('c3')
 L('deadline5');call('now');h('48ba00f2052a01000000 4801d0');j('0f80','io');h('c3')
 # Min nonzero active deadline. (Next heartbeat due is deliberately separate.)
 L('active.limit');h('31c0')
 for i,off in enumerate((0x800,0x808,0x810,0x818,0x858)):
  h('498b97'+u(off).hex()+' 4885d2');z('limit.next'+str(i))
  h('4885c0');z('limit.set'+str(i));h('4839d0');jb('limit.next'+str(i))
  L('limit.set'+str(i));h('4889d0');L('limit.next'+str(i))
 h('c3')
 # waitio(edi fd, esi events, rdx abs ns): 1 readiness (including HUP/ERR), 0 deadline.
 # ppoll recomputes relative timespec on EINTR; no descriptor flag mutation.
 L('waitio');h('4189bf30080000 664189b734080000 6641c787360800000000 49899728080000')
 L('wait.again');call('now');h('498b9728080000 4839d0');j('0f83','wait.expired')
 h('4829c2 4889d0 31d2 b900ca9a3b 48f7f1 49898760080000 49899768080000')
 h('498dbf30080000 be01000000 498d9760080000 4531d2 4531c0');sc(271)
 h('4883f8fc');z('wait.again');h('4885c0');neg('io');z('wait.expired')
 h('410fb78736080000')
 h('410fb79734080000 83ca38 85d0');z('wait.again');h('b801000000 c3')
 L('wait.expired');h('31c0 c3')
 # decimal(eax, rdi) -> six zero-padded digits; clobbers caller saves.
 L('decimal');h('4883c705 b906000000 41b80a000000')
 L('decimal.loop');h('31d2 41f7f0 80c230 8817 48ffcf ffc9');nz('decimal.loop');h('c3')
 # draw static GUI; clear without generating exposure then draw boxes and text.
 L('draw');h('4883ec08');call('deadline3');h('49898758080000')
 emit('clear',request(61,0,u(0)+struct.pack('<hhHH',0,0,0,0)),[(4,4)])
 def rect(name,x,y,w,ht):
  emit(name,request(67,0,u(0,0)+struct.pack('<hhHH',x,y,w,ht)),[(4,4),(8,8)],(12,))
 def text(name,x,y,value,dynamic=None):
  data=request(76,len(value),u(0,0)+struct.pack('<hh',x,y)+pad(value))
  if dynamic is None:emit(name,data,[(4,4),(8,8)],(12,))
  else:
   templates[name]=data;j('488d35','t.'+name);h('498dbf00010000 b9'+u(len(data)).hex()+' f3a4 418b4704 41898704010000 418b4708 41898708010000 418b47'+f'{dynamic:02x}'+' 498dbf10010000');call('decimal')
   translate((12,))
   h('498db700010000 ba'+u(len(data)).hex());call('send')
 h('41837f6801');z('draw.full')
 text('resize.notice',8,20,b'Resize to at least 540 x 360.')
 text('resize.escape',8,38,b'Max 32767 each; Escape closes.')
 go('draw.return')
 L('draw.full')
 text('heading',25,32,b'INVENTORY TALLY')
 text('hint',25,51,b'Tab/Shift-Tab focus; Enter/Space act; Shift = 10,000')
 for i,y in enumerate((76,136,196)):
  text('label'+str(i),28,y+22,(b'Received',b'Packed',b'Rejected')[i]);rect('minus.rect'+str(i),250,y,50,36);rect('plus.rect'+str(i),410,y,50,36)
  text('minus.text'+str(i),272,y+22,b'-');text('plus.text'+str(i),432,y+22,b'+');text('number'+str(i),331,y+22,b'000000',32+4*i)
 for name,x,w,label in [('reset',25,125,b'Reset all'),('export',195,135,b'Export CSV'),('close',380,135,b'Close')]:
  rect(name+'.rect',x,280,w,44);text(name+'.text',x+16,307,label)
 h('4183bf8008000000');nz('status.partial');h('41837f1c01');z('status.ok');h('41837f1c02');z('status.fail');text('status.idle',25,345,b'Export writes one CSV row to stdout.');go('draw.done')
 L('status.ok');text('status.saved',25,345,b'Exported CSV row.');go('draw.done')
 L('status.fail');text('status.error',25,345,b'Export failed.');go('draw.done')
 L('status.partial');text('status.partial',25,345,b'Partial CSV; further export disabled.');L('draw.done')
 # Two concentric outlines outside hitbox, no color-only focus signal.
 h('41837f5c01');nz('draw.return')
 boxes=[(x,y,50,36) for y in (76,136,196) for x in (250,410)]+[(25,280,125,44),(195,280,135,44),(380,280,135,44)]
 for i,(x,y,w,ht) in enumerate(boxes):
  h('41837f2c'+f'{i:02x}');nz('focus.next'+str(i))
  data=request(67,0,u(0,0)+struct.pack('<hhHHhhHH',x-3,y-3,w+6,ht+6,x-2,y-2,w+4,ht+4))
  emit('focus.rect'+str(i),data,[(4,4),(8,8)],(12,20));go('draw.return');L('focus.next'+str(i))
 L('draw.return');h('49c7875808000000000000 4883c408 c3')
 export_helpers(a)
 L('auth');a.b.extend(bytes.fromhex('6c000b000000120010000000')+pad(b'MIT-MAGIC-COOKIE-1'))
 L('noauth.data');a.b.extend(bytes.fromhex('6c000b000000000000000000'))
 for n,b in templates.items():L('t.'+n);a.b.extend(b)
 return a.finish(),rs
def parse_base():
 req=(BASE/'v6.pzs').read_bytes();exe=(BASE/'v6.elf').read_bytes()
 assert sha(req)==BASE_REQ_SHA and sha(exe)==BASE_ELF_SHA
 magic,target,ncat,nc,nr,entry,eo,litlen,res=struct.unpack_from('<8s8I',req)
 assert (magic,target,nc,entry,eo,res)==(b'PZSDK01\0',1,3,0,0,0)
 cat=req[40:40+ncat];assert sha(cat)==CAT_PIN
 off=40+ncat;positions=[]
 for i in range(nc):
  positions.append(struct.unpack_from('<6I32s',req,off+56*i))
 off+=56*nc;rs=[struct.unpack_from('<6I',req,off+24*i) for i in range(nr)];off+=24*nr
 assert off+litlen==len(req)
 _,_,count,payload,_=struct.unpack_from('<8s4I',cat);pos=24+56*count;tab={}
 for i in range(count):
  j=24+56*i;id,v,n,al,k,r=struct.unpack_from('<6I',cat,j);b=cat[pos:pos+n];pos+=n;assert not r and hashlib.sha256(b).digest()==cat[j+24:j+56];tab[id]=b
 assert pos==len(cat)
 cs=[]
 for id,v,n,m,al,k,hash_ in positions:
  data=tab[id] if id else req[off:]
  assert len(data)==n==m and hashlib.sha256(data).digest()==hash_ and k==0
  cs.append((id,v,data,m,al,k))
 assert [v[0] for v in cs]==[0,100,101]
 assert linked(cs,rs)==exe and wire(cat,cs,rs)==req
 return cat,cs,exe
def wire(cat,cs,rs):
 return b'PZSDK01\0'+u(1,len(cat),len(cs),len(rs),0,0,len(cs[0][2]),0)+cat+b''.join(u(i,v,len(b),m,al,k)+hashlib.sha256(b).digest() for i,v,b,m,al,k in cs)+b''.join(u(*r) for r in rs)+cs[0][2]
def linked(cs,rs):
 # External independent RX-only ELF layout oracle, no instruction selection.
 data=bytearray(288);offset=[]
 for i,v,b,m,al,k in cs:
  assert m==len(b) and k==0
  data.extend(b'\0'*((-len(data))%al));offset.append(len(data));data.extend(b)
 for src,o,dst,t,k,res in rs:
  assert k==1 and res==0 and data[offset[src]+o:offset[src]+o+4]==b'\0'*4
  struct.pack_into('<i',data,offset[src]+o,offset[dst]+t-(offset[src]+o+4))
 h=struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x400000+offset[0],64,0,0,64,56,4,0,0,0)
 ph=struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,len(data),len(data),4096)+bytes(112)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)
 data[:288]=h+ph;return bytes(data)
def patch(old,new):
 n=0
 while n<min(len(old),len(new)) and old[n]==new[n]:n+=1
 t=0
 while t<min(len(old),len(new))-n and old[len(old)-1-t]==new[len(new)-1-t]:t+=1
 a=len(old)-n-t;b=len(new)-n-t
 return b'PZPAT01\0'+u(len(old),len(new),1,0)+hashlib.sha256(old).digest()+hashlib.sha256(new).digest()+u(n,a,b,0)+old+new[n:n+b]
def evidence():
 cat,cs,old=parse_base();code,rs=caller();cs[0]=(0,0,code,len(code),16,0)
 new=linked(cs,rs)
 helper=helper_caller();hc=[(0,0,helper,len(helper),16,0)];he=linked(hc,[])
 return {'v7.pzs':wire(cat,cs,rs),'v7.elf':new,'v7.hex':(new.hex(' ')+'\n').encode(),'progress.pzs':wire(cat,hc,[]),'progress.elf':he,'progress.hex':(he.hex(' ')+'\n').encode(),'forward.pzp':patch(old,new),'reverse.pzp':patch(new,old)}
def build(out):
 out.mkdir(parents=True,exist_ok=True)
 for n,b in evidence().items():
  p=out/n;p.write_bytes(b);p.chmod(0o755 if n.endswith('.elf') else 0o644);print(n,len(b),sha(b))
if __name__=='__main__':build(pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'fixtures')
