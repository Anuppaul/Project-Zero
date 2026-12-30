"""External native ABI tests, instrumented Xlib callbacks, not display acceptance."""
from pathlib import Path
import ctypes as C,mmap,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image
from clipboard import append,slots
Q=C.c_uint64
def main():
 a=Image();sig={}
 def host(n,op='ff15'):
  a.rel(op,'@'+n);sig[n]=None
 append(a,host)
 for n in ['edit','commit']:
  a.label(n);host(n,'ff25')
 for n in sig:a.label('@'+n);a.h('0000000000000000')
 for n in ['display','window','cursor','anchor','length','text','epoch',*slots]:
  a.label(n);a.b.extend(bytes(1024 if n in ('text','clip_data') else 8))
 raw=a.finish();m=mmap.mmap(-1,len(raw),prot=7);m.write(raw)
 base=C.addressof(C.c_char.from_buffer(m));ptr=lambda n:base+a.labels[n]
 def write(n,x):struct.pack_into('<Q',m,a.labels[n],x)
 def read(n):return struct.unpack_from('<Q',m,a.labels[n])[0]
 def call(n,*args):return C.CFUNCTYPE(C.c_int64,*([Q]*len(args)))(ptr(n))(*args)
 callbacks=[];atoms={};owner=[0];ops=[];changes=[];notify=[];commits=[];frees=[];props=[];reply=[None];retained=[]
 def install(n,k,fn):
  f=C.CFUNCTYPE(Q,*([Q]*k))(fn);callbacks.append(f);write('@'+n,C.cast(f,C.c_void_p).value)
 def intern(d,name,flag):
  key=C.string_at(name).decode();atoms[key]=1000+len(atoms);return atoms[key]
 def own(d,atom,w,time):owner[0]=w;ops.append(('own',time));return 1
 def change(d,w,p,t,f,mode,data,n):
  values=C.string_at(data,n) if f==8 else tuple((Q*n).from_address(data));changes.append((d,w,p,t,f,values));return 0
 def send(d,w,propagate,mask,event):
  notify.append(struct.unpack_from('<i4xQi4x6Q',C.string_at(event,80)));return 1
 def get(d,w,p,off,size,delete,t,typ,fmt,nitems,trail,data):
  v,ft,kind,left=reply[0];b=C.create_string_buffer(v);retained.append(b)
  Q.from_address(typ).value=kind;C.c_uint32.from_address(fmt).value=ft
  Q.from_address(nitems).value=len(v);Q.from_address(trail).value=left;Q.from_address(data).value=C.addressof(b)
  return 0
 install('XInternAtom',3,intern);install('XSetSelectionOwner',4,own)
 install('XGetSelectionOwner',2,lambda *_:owner[0]);install('XChangeProperty',8,change);install('XSendEvent',5,send)
 install('XFlush',1,lambda d:0);install('XDeleteProperty',3,lambda *x:props.append(x) or 0)
 install('XConvertSelection',6,lambda *x:ops.append(('convert',*x)) or 0)
 install('XGetWindowProperty',12,get);install('XFree',1,lambda p:frees.append(p) or 0)
 install('edit',6,lambda *x:ops.append(('edit',*x)) or 0)
 install('commit',2,lambda p,n:commits.append(C.string_at(p,n)) or 0)
 write('display',100);write('window',200);write('epoch',7)
 assert call('clip_init')==0
 raw='A বাংলা B'.encode();C.memmove(ptr('text'),raw,len(raw));write('cursor',1);write('anchor',len(raw)-1)
 assert call('clip_copy',0,50)==0
 data=raw[1:-1];assert read('clip_bytes')&0xffffffff==len(data) and C.string_at(ptr('clip_data'),len(data))==data
 def ev(*q):
  b=(Q*24)();b[0]=q[0]
  for i,x in enumerate(q[1:],3):b[i]=x
  return b
 def req(target,prop=800,select=atoms['CLIPBOARD']):
  b=ev(30,100,200,300,select,target,prop,51);assert call('clip_request',C.addressof(b))==0
 req(atoms['UTF8_STRING']);assert changes[-1]==(100,300,800,atoms['UTF8_STRING'],8,data)
 assert notify[-1][-2:]==(800,51)
 req(atoms['TARGETS']);assert changes[-1][-1]==tuple(atoms[k] for k in ['TARGETS','TIMESTAMP','UTF8_STRING','TEXT','text/plain;charset=utf-8'])
 req(atoms['TIMESTAMP']);assert changes[-1][-1]==(50,)
 req(atoms['TEXT'],0);assert changes[-1][2]==atoms['TEXT']
 old=len(changes);req(9999);assert len(changes)==old and notify[-1][-2]==0
 req(atoms['UTF8_STRING'],select=999);assert len(changes)==old and notify[-1][-2]==0
 assert call('clip_copy',1,52)==0 and ops[-1][0]=='edit' and ops[-1][2]==1
 b=ev(29,100,200,atoms['CLIPBOARD'],51);call('clip_clear',C.addressof(b));assert read('clip_owned')&0xffffffff==1
 b=ev(29,100,200,atoms['CLIPBOARD'],53);call('clip_clear',C.addressof(b));assert read('clip_owned')&0xffffffff==0
 utf=atoms['UTF8_STRING'];prop=atoms['PROJECT_ZERO_SELECTION'];sel=atoms['CLIPBOARD']
 def paste(time,payload,kind=utf,fmt=8,left=0,epoch=False,wrongtime=False,none=False):
  assert call('clip_paste',time)==0;assert call('clip_paste',time+10)<0
  reply[0]=(payload,fmt,kind,left)
  if epoch:write('epoch',read('epoch')+1)
  if wrongtime:
   b=ev(31,100,200,sel,utf,prop,time+1);call('clip_notify',C.addressof(b));assert read('clip_pending')&0xffffffff==1
  b=ev(31,100,200,sel,utf,0 if none else prop,time);call('clip_notify',C.addressof(b));assert read('clip_pending')&0xffffffff==0
 paste(60,'কর্ম English'.encode(),wrongtime=True);assert commits==['কর্ম English'.encode()]
 for i,kw in enumerate([dict(kind=999),dict(fmt=32),dict(left=1),dict(epoch=True),dict(none=True)]):
  paste(70+i,b'x',**kw);assert len(commits)==1
 paste(80,b'x'*1024);assert len(commits)==2 and len(commits[-1])==1024
 paste(81,b'x'*1025);assert len(commits)==2
 paste(82,b'');assert len(commits)==2
 assert len(frees)==8, len(frees)
 print('PASS native X11 clipboard ABI: UTF8, TARGETS, TIMESTAMP, TEXT, legacy property, refusal, cut, stale clear, pending/time/epoch, oversize, format/type/trailing and XFree')
if __name__=='__main__':main()
