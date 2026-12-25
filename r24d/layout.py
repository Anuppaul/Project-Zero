"""Literal native instructions; X11 wire records and component relocations are data packing."""
import sys,struct,hashlib
from pathlib import Path
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r26b'))
from fixtures import base_entries,pack,wire,linked
from services import entries as services
from byte_layout import Image
def u(*v):return struct.pack('<'+'I'*len(v),*v)
def request(op,minor,body):
 assert len(body)%4==0
 return struct.pack('<BBH',op,minor,1+len(body)//4)+body
def pad(b):return b+b'\0'*((-len(b))%4)
def build(version):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[];templates={}
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jb=lambda x:j('0f82',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 # r15 frame. fd0, win4,gc8,font12,root16,white20,black24,status28,counts32/36/40.
 # scratch +0x100; event +0x200; cookie +0x300; setup reply +0x1000 (<=16384).
 h('fc 48833c2402');nz('usage');h('488b742410 4881ec00500000 4989e7')
 h('4c89ff 31c0 b900020000 f348ab') # initialize first 4096 bytes
 # ignore SIGPIPE for both socket and stdout errors
 h('49c7878000000001000000 bf0d000000 498db780000000 31d2 41ba08000000');sc(13);h('4885c0');neg('io')
 # fd selector: arg original pointer was in rsi but sigaction clobbered; recover from original stack.
 h('498bb710500000 66813e6664');nz('unix');h('807e0200');nz('usage');h('41c70703000000');go('cookie')
 L('unix');h('803e2f');nz('usage')
 # sockaddr_un +0x400, family AF_UNIX, pathname NUL <=107. Original argument via rsi.
 h('6641c787000400000100 498dbf02040000 31c9')
 L('path');h('8a040e 88040f 84c0');z('path.done');h('ffc1 83f96b');ja('usage');go('path')
 L('path.done');h('bf01000000 be01000000 31d2');sc(41);h('4885c0');neg('io');h('418907 89c7 498db700040000 ba6e000000');sc(42);h('4885c0');neg('io')
 L('cookie');h('4531f6')
 L('cookie.read');h('ba11000000 4c29f2');z('usage');h('31ff 4b8db43700030000');svc(1);h('4885c0');neg('io');z('cookie.done');h('4901c6');go('cookie.read')
 L('cookie.done');h('4d85f6');z('noauth');h('4983fe10');nz('usage')
 # setup auth header + name (padded), then secret; scratch +0x100.
 j('488d35','auth');h('498dbf00010000 b920000000 f3a4 498db700030000 b910000000 f3a4 498db700010000 ba30000000');call('send');go('setup')
 L('noauth');j('488d35','noauth.data');h('ba0c000000');call('send')
 L('setup');h('498db700020000 ba08000000');call('readexact');h('4180bf0002000001');nz('io');h('664183bf020200000b');nz('io')
 h('410fb79706020000 c1e202 83fa20');jb('io');h('81fa00400000');ja('io');h('41895730 498db700100000');call('readexact')
 # root offset = 32+aligned vendor len+8*pixmap formats; root must have 40 bytes, roots>=1.
 h('4180bf1410000000');z('io');h('410fb78710100000 83c003 83e0fc 410fb69715100000 8d44d020 89c2 83c228 413b5730');ja('io')
 h('498db40700100000 8b06 41894710 8b4608 41894714 8b460c 41894718')
 h('418b8708100000 83e003 83f803');nz('io');h('418b8704100000 a903000000');nz('io')
 h('89c2 83ca01 41895704 89c2 83ca02 41895708 83c803 4189470c')
 # template copy to scratch, with native ID substitutions.
 def emit(label,data,patches):
  templates[label]=data;j('488d35','t.'+label);h('498dbf00010000 b9'+u(len(data)).hex()+' f3a4')
  for dst,src in patches:
   h('418b47'+f'{src:02x}'+' 418987'+u(0x100+dst).hex())
  h('498db700010000 ba'+u(len(data)).hex());call('send')
 emit('window',request(1,0,struct.pack('<IIhhHHHHII',0,0,20,20,540,360,0,1,0,0x802)+u(0,0x28004)),[(4,4),(8,16),(32,20)])
 title=b'Inventory Tally'
 emit('title',request(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
 emit('font',request(45,0,u(0)+struct.pack('<HH',5,0)+pad(b'fixed')),[(4,12)])
 emit('gc',request(55,0,u(0,0,0x400c,0,0,0)),[(4,8),(8,4),(16,24),(20,20),(24,12)])
 emit('map',request(8,0,u(0)),[(4,4)])
 # Event loop. 32-byte fixed core events only; error/reply or generic event fail closed.
 L('event');h('498db700020000 ba20000000');call('readexact')
 h('410fb68700020000 83e07f 83f80c');z('expose');h('83f804');z('button');h('83f811');z('quit');h('83f800');z('io');h('83f801');z('io');h('83f823');z('io');go('event')
 L('expose');h('664183bf1002000000');nz('event');call('draw');go('event')
 L('button');h('4180bf0102000001');nz('event');h('418b870c020000 413b4704');nz('event')
 h('410fbf8718020000 410fbf971a020000 b901000000 6641f7871c0200000100');z('step.ready');h('b910270000');L('step.ready')
 # coordinate hit boxes half-open. row button ranges [250,300),[410,460), y=[76/136/196,+36).
 for index,y in enumerate((76,136,196)):
  h('81fa'+u(y).hex());jb('row.next'+str(index));h('81fa'+u(y+36).hex());ja('row.next'+str(index));z('row.next'+str(index))
  h('3dfa000000');jb('event');h('3d2c010000');jb('minus'+str(index));h('3d9a010000');jb('event');h('3dcc010000');jb('plus'+str(index));go('event')
  L('row.next'+str(index))
 h('81fa18010000');jb('event');h('81fa44010000');ja('event');z('event')
 h('83f819');jb('event');h('3d96000000');jb('reset');h('3dc3000000');jb('event');h('3d4a010000');jb('export');h('3d7c010000');jb('event');h('3d03020000');jb('quit');go('event')
 for i in range(3):
  off=32+4*i;L('minus'+str(i));h('418b47'+f'{off:02x}'+' 29c8');j('0f83','minus.store'+str(i));h('31c0');L('minus.store'+str(i));h('418947'+f'{off:02x}');go('changed')
  L('plus'+str(i));h('418b47'+f'{off:02x}'+' 01c8 3d3f420f00');j('0f86','plus.store'+str(i));h('b83f420f00');L('plus.store'+str(i));h('418947'+f'{off:02x}');go('changed')
 # v1 known defect clears Packed twice; v2 corrects last displacement.
 L('reset');h('41c7472000000000 41c7472400000000 41c747'+('24' if version==1 else '28')+'00000000');go('changed')
 L('changed');h('41c7471c00000000');call('draw');go('event')
 L('export')
 for i,off in enumerate((0x500,0x507,0x50e)):
  h('418b47'+f'{32+4*i:02x}'+' 498dbf'+u(off).hex());call('decimal')
  h('41c687'+u(off+6).hex()+('0a' if i==2 else '2c'))
 h('bf01000000 498db700050000 ba15000000');svc(2);h('4883f815');nz('export.fail');h('41c7471c01000000');go('export.done')
 L('export.fail');h('41c7471c02000000')
 L('export.done');call('draw');go('event')
 L('quit');h('31ff');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000')
 L('exit');sc(60);h('0f0b')
 # send exact on display descriptor; read exact bounded via repeated read_some.
 L('send');h('418b3f 52');svc(2);h('5a 4839d0');nz('io');h('c3')
 L('readexact');h('53 4156 4155 4989f5 4989d6')
 L('read.loop');h('418b3f 4c89ee 4c89f2');svc(1);h('4885c0');j('0f8e','io');h('4901c5 4929c6');nz('read.loop');h('415d 415e 5b c3')
 # decimal(eax, rdi) -> six zero-padded digits; clobbers caller saves.
 L('decimal');h('4883c705 b906000000 41b80a000000')
 L('decimal.loop');h('31d2 41f7f0 80c230 8817 48ffcf ffc9');nz('decimal.loop');h('c3')
 # draw static GUI; clear without generating exposure then draw boxes and text.
 L('draw');h('4883ec08')
 emit('clear',request(61,0,u(0)+struct.pack('<hhHH',0,0,0,0)),[(4,4)])
 def rect(name,x,y,w,ht):
  emit(name,request(67,0,u(0,0)+struct.pack('<hhHH',x,y,w,ht)),[(4,4),(8,8)])
 def text(name,x,y,value,dynamic=None):
  data=request(76,len(value),u(0,0)+struct.pack('<hh',x,y)+pad(value))
  if dynamic is None:emit(name,data,[(4,4),(8,8)])
  else:
   templates[name]=data;j('488d35','t.'+name);h('498dbf00010000 b9'+u(len(data)).hex()+' f3a4 418b4704 41898704010000 418b4708 41898708010000 418b47'+f'{dynamic:02x}'+' 498dbf10010000');call('decimal')
   h('498db700010000 ba'+u(len(data)).hex());call('send')
 text('heading',25,32,b'INVENTORY TALLY')
 text('hint',25,51,b'Click +/-; Shift-click changes by 10,000')
 for i,y in enumerate((76,136,196)):
  text('label'+str(i),28,y+22,(b'Received',b'Packed',b'Rejected')[i]);rect('minus.rect'+str(i),250,y,50,36);rect('plus.rect'+str(i),410,y,50,36)
  text('minus.text'+str(i),272,y+22,b'-');text('plus.text'+str(i),432,y+22,b'+');text('number'+str(i),331,y+22,b'000000',32+4*i)
 for name,x,w,label in [('reset',25,125,b'Reset all'),('export',195,135,b'Export CSV'),('close',380,135,b'Close')]:
  rect(name+'.rect',x,280,w,44);text(name+'.text',x+16,307,label)
 h('41837f1c01');z('status.ok');h('41837f1c02');z('status.fail');text('status.idle',25,345,b'Export writes one CSV row to stdout.');go('draw.done')
 L('status.ok');text('status.saved',25,345,b'Exported CSV row.');go('draw.done')
 L('status.fail');text('status.error',25,345,b'Export failed.');L('draw.done');h('4883c408 c3')
 L('auth');a.b.extend(bytes.fromhex('6c000b000000120010000000')+pad(b'MIT-MAGIC-COOKIE-1'))
 L('noauth.data');a.b.extend(bytes.fromhex('6c000b000000000000000000'))
 for n,b in templates.items():L('t.'+n);a.b.extend(b)
 code=a.finish();es=base_entries()+services();tab={i:(v,b,al,k) for i,v,b,al,k in es};cs=[(0,0,code,len(code),16,0)]
 for i in (100,101):
  v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
 return wire(pack(es),cs,rs),linked(cs,rs)
def patch(old,new):
 diff=[i for i,(x,y) in enumerate(zip(old,new)) if x!=y];assert len(old)==len(new) and len(diff)==1,diff
 i=diff[0];return b'PZPAT01\0'+u(len(old),len(new),1,0)+hashlib.sha256(old).digest()+hashlib.sha256(new).digest()+u(i,1,1,0)+old+new[i:i+1]
def evidence():
 w1,b1=build(1);w2,b2=build(2)
 return {'v1.pzs':w1,'v2.pzs':w2,'v1.elf':b1,'v2.elf':b2,'forward.pzp':patch(b1,b2),'reverse.pzp':patch(b2,b1)}
if __name__=='__main__':
 for n,b in evidence().items():
  p=R/'fixtures'/n;p.write_bytes(b)
  if n.endswith('.elf'):p.chmod(0o755)
