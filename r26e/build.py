"""External literal byte layout and X11 wire data packing; no compiler/assembler."""
import argparse, hashlib, struct, subprocess, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='243c6a7a7c17980bca9e996b0c59ae3e5bc1c8accf1a3960ea3cbcce55e2d8c7'

def components(Image):
 # 107: rect_hit(packed rect, i32 x, i32 y), half-open.
 a=Image();h,L,j=a.h,a.label,a.rel
 h('0fbfc7 39c6');j('0f8c','no');h('29c6 48c1ef10 0fbfc7 39c2');j('0f8c','no');h('29c2 48c1ef10 0fb7c7 39c6');j('0f83','no');h('48c1ef10 0fb7c7 39c2');j('0f83','no');h('b801000000 c3');L('no');h('31c0 c3')
 hit=a.finish()
 # 108: X11 PolyFillRectangle(out,drawable,gc,packed rect); exact 20 bytes.
 a=Image();h,L,j=a.h,a.label,a.rel
 h('4885ff');j('0f84','bad');h('c70746000500 897704 895708 48894f0c b814000000 c3');L('bad');h('b8eaffffff c3')
 draw=a.finish()
 # 109: toggle(state, hit, button), invalid state/hit -EINVAL.
 a=Image();h,L,j=a.h,a.label,a.rel
 h('83ff01');j('0f87','bad');h('83fe01');j('0f87','bad');h('89f8 83fa01');j('0f85','done');h('31f0');L('done');h('c3');L('bad');h('b8eaffffff c3')
 state=a.finish()
 return [(107,1,hit,16,0),(108,1,draw,16,0),(109,1,state,16,0)]

def u(*v):return struct.pack('<'+'I'*len(v),*v)
def request(op,minor,body):
 assert len(body)%4==0
 return struct.pack('<BBH',op,minor,1+len(body)//4)+body
def pad(b):return b+b'\0'*((-len(b))%4)
def caller(Image):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[];templates={}
 z=lambda x:j('0f84',x);nz=lambda x:j('0f85',x);neg=lambda x:j('0f88',x);ja=lambda x:j('0f87',x);jb=lambda x:j('0f82',x);go=lambda x:j('e9',x);call=lambda x:j('e8',x)
 def sc(n):h('b8'+u(n).hex()+' 0f05')
 def svc(i):h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 # r15 frame. fd0, win4,gc8,font12,root16,white20,black24,states32/36,coords40/44.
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
 emit('window',request(1,0,struct.pack('<IIhhHHHHII',0,0,20,20,360,220,0,1,0,0x802)+u(0,0x28004)),[(4,4),(8,16),(32,20)])
 title=b'Signal Panel'
 emit('title',request(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
 emit('font',request(45,0,u(0)+struct.pack('<HH',5,0)+pad(b'fixed')),[(4,12)])
 emit('gc',request(55,0,u(0,0,0x400c,0,0,0)),[(4,8),(8,4),(16,24),(20,20),(24,12)])
 emit('map',request(8,0,u(0)),[(4,4)])

 # Independent app event loop, two on/off widgets and close button.
 # r15 offsets 32/36 states; 40/44 coordinates. Transport is the existing
 # reviewed R24-D convention; GUI components are separate catalog IDs.
 def packed(x,y,w,ht):return struct.pack('<hhHH',x,y,w,ht).hex()
 L('event');h('498db700020000 ba20000000');call('readexact')
 h('410fb68700020000 83e07f 83f80c');z('expose');h('83f804');z('button');h('83f811');z('quit');h('83f800');z('io');h('83f801');z('io');h('83f823');z('io');go('event')
 L('expose');h('418b8704020000 413b4704');nz('event');h('664183bf1002000000');nz('event');call('draw');go('event')
 L('button');h('4180bf0102000001');nz('event');h('418b870c020000 413b4704');nz('event')
 h('410fbf8718020000 41894728 410fbf871a020000 4189472c')
 for i,y in enumerate((55,115)):
  h('48bf'+packed(200,y,100,40)+' 418b7728 418b572c');svc(3)
  h('89c6 418b7f'+f'{32+4*i:02x}'+' ba01000000');svc(5)
  h('418947'+f'{32+4*i:02x}')
 h('48bf'+packed(20,175,100,32)+' 418b7728 418b572c');svc(3);h('85c0');nz('quit');call('draw');go('event')
 L('quit');h('31ff');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('io');h('bf03000000')
 L('exit');sc(60);h('0f0b')
 L('send');h('418b3f 52');svc(2);h('5a 4839d0');nz('io');h('c3')
 L('readexact');h('53 4156 4155 4989f5 4989d6')
 L('read.loop');h('418b3f 4c89ee 4c89f2');svc(1);h('4885c0');j('0f8e','io');h('4901c5 4929c6');nz('read.loop');h('415d 415e 5b c3')
 L('draw');h('4883ec08')
 emit('clear',request(61,0,u(0)+struct.pack('<hhHH',0,0,0,0)),[(4,4)])
 def outline(name,x,y,w,ht):emit(name,request(67,0,u(0,0)+struct.pack('<hhHH',x,y,w,ht)),[(4,4),(8,8)])
 def text(name,x,y,value):emit(name,request(76,len(value),u(0,0)+struct.pack('<hh',x,y)+pad(value)),[(4,4),(8,8)])
 text('heading',20,28,b'SIGNAL PANEL')
 for i,y in enumerate((55,115)):
  text('label'+str(i),20,y+25,(b'Input A',b'Input B')[i]);outline('outline'+str(i),200,y,99,39)
  h('41837f'+f'{32+4*i:02x}'+'00');z('off'+str(i))
  # reusable drawing component builds actual request in scratch.
  h('498dbf00010000 418b7704 418b5708 48b9'+packed(204,y+4,92,32));svc(4)
  h('83f814');nz('io');h('498db700010000 ba14000000');call('send')
  text('on'+str(i),145,y+25,b'ON');go('after'+str(i))
  L('off'+str(i));text('off'+str(i),145,y+25,b'OFF');L('after'+str(i))
 outline('close',20,175,99,31);text('close.text',40,195,b'Close')
 h('4883c408 c3')
 L('auth');a.b.extend(bytes.fromhex('6c000b000000120010000000')+pad(b'MIT-MAGIC-COOKIE-1'))
 L('noauth.data');a.b.extend(bytes.fromhex('6c000b000000000000000000'))
 for n,b in templates.items():L('t.'+n);a.b.extend(b)
 return a.finish(),rs

def digest(b):return hashlib.sha256(b).digest()
def parse_catalog(raw):
 assert digest(raw).hex()==PIN
 magic,target,n,payload,reserved=struct.unpack_from('<8s4I',raw)
 assert (magic,target,reserved)==(b'PZCAT01\0',1,0)
 cursor=24+56*n;assert cursor+payload==len(raw);entries=[]
 for i in range(n):
  id,v,size,align,k,r=struct.unpack_from('<6I',raw,24+56*i)
  b=raw[cursor:cursor+size];cursor+=size
  assert r==0 and digest(b)==raw[24+56*i+24:24+56*(i+1)]
  entries.append((id,v,b,align,k))
 assert cursor==len(raw);return entries

def catalog(entries):
 payload=b''.join(x[2] for x in entries)
 return b'PZCAT01\0'+struct.pack('<4I',1,len(entries),len(payload),0)+b''.join(struct.pack('<6I',i,v,len(b),al,k,0)+digest(b) for i,v,b,al,k in entries)+payload

def main():
 p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=HERE.parent);p.add_argument('--prior',type=Path,default=HERE.parent/'r26d/fixtures/text.pzc');p.add_argument('--out',type=Path,required=True);o=p.parse_args()
 root=o.root.resolve();sys.path.insert(0,str(root/'r24a'));from byte_layout import Image
 entries=parse_catalog(o.prior.read_bytes());new=components(Image);entries+=new;cat=catalog(entries);tab={i:(v,b,al,k) for i,v,b,al,k in entries}
 app,rs=caller(Image);cs=[(0,0,app,len(app),16,0)]
 for i in (100,101,107,108,109):
  v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
 wire=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rs),0,0,len(app),0)+cat+b''.join(struct.pack('<6I',i,v,len(b),m,al,k)+digest(b) for i,v,b,m,al,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+app
 exe=subprocess.run([root/'r26a/pz-sdk',digest(cat).hex()],input=wire,check=True,capture_output=True).stdout
 subprocess.run([root/'r25g/pz-core','inspect'],input=exe,check=True,capture_output=True)
 o.out.mkdir(parents=True,exist_ok=True)
 for name,data in [('gui.pzc',cat),('signal-panel.pzs',wire),('signal-panel',exe)]+[(f'{i}.bin',b) for i,v,b,al,k in new]+[(f'{i}.hex',(b.hex()+'\n').encode()) for i,v,b,al,k in new]: (o.out/name).write_bytes(data)
 (o.out/'signal-panel').chmod(0o755);print('components',[(i,len(b)) for i,v,b,al,k in new],'ELF',len(exe),'catalog',digest(cat).hex())
if __name__=='__main__':main()
