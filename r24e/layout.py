"""External literal machine-byte layout; no compiler or assembler."""
import argparse,base64,hashlib,json,struct,subprocess,sys
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
sys.path.insert(0,str(ROOT/'r24a'))
from byte_layout import Image,imm
PIN='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
IDS=(100,101,106,110,111,112,113,114)
def digest(b):return hashlib.sha256(b).digest()
def caller(correct):
 a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
 def svc(i):
  h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
 def go(x):j('e9',x)
 def z(x):j('0f84',x)
 def nz(x):j('0f85',x)
 def neg(x):j('0f88',x)
 def call(x):j('e8',x)
 # Stack record: region[0:16], fd[16:20], lifecycle[20:24],
 # counters starting 24 in 8-byte slots; row width at 96; sigaction at 128,
 # output at 160 (608 bytes remain). Initial stack aligned per SysV.
 h('48833c2401');nz('usage')
 h('4881ec00030000 fc 4889e7 31c0 b960000000 f348ab c7442410ffffffff 4531f6')
 # Ignore SIGPIPE (rt_sigaction).
 h('48c784248000000001000000 bf0d000000 488db42480000000 31d2 41ba08000000 b80d000000 0f05 4885c0');neg('early_io')
 # Start, acquire region + duplicate stdin.
 h('31ff 31f6 31d2');svc(8);h('83f801');nz('early_life')
 h('89442414 4889e7 be01000100');svc(4);h('4885c0');neg('io')
 h('4c8b2424 488d7c2410 31f6');svc(6);h('4885c0');neg('io')
 h('4531ed')
 L('read');h('ba01000100 4c29ea');z('large')
 h('4881fa00000100');j('0f86','read_size');h('ba00000100')
 L('read_size');h('8b7c2410 4b8d342c');svc(1);h('4885c0');neg('io');z('eof')
 h('4901c5');go('read')
 L('eof');h('4c89e7 4c89ee');svc(3);h('4885c0');neg('utf8')
 # r8 cursor, r9 exclusive end, r10d state (0 start/1 plain/2 quoted/3 closed),
 # r11d current field has decoded content. r13 immutable byte count.
 h('4c896c2418 4d89e0 4f8d0c2c 4531d2 4531db')
 L('scan');h('4d39c8');z('scan_eof')
 h('410fb600 49ffc0 84c0');z('csv')
 h('4183fa02');z('quoted')
 h('4183fa03');z('closed')
 h('3c22');z('open_quote')
 go('outside')
 L('quoted');h('3c22');z('close_quote');h('41bb01000000');go('scan')
 L('close_quote');h('41ba03000000');go('scan')
 L('closed');h('3c22');nz('outside')
 # Intentional v1 defect: escaped quote not counted as content. v2 sets 1.
 h('41ba02000000 41bb'+imm(1 if correct else 0));go('scan')
 L('open_quote');h('4585d2');nz('csv')
 h('41ba02000000 48ff442438');go('scan') # quoted_fields++
 L('outside')
 h('3c2c');z('comma');h('3c0a');z('newline');h('3c0d');z('cr')
 h('4183fa03');z('csv')
 h('41ba01000000 41bb01000000');go('scan')
 L('comma');call('field');go('scan')
 L('cr');h('4d39c8');z('csv');h('4180380a');nz('csv');h('49ffc0')
 L('newline');call('field');call('row');go('scan')
 L('scan_eof');h('4183fa02');z('csv')
 # No spurious record after final LF/CRLF. A prior comma implies pending empty field.
 h('4585d2');nz('last_row');h('48837c246000');z('drain')
 L('last_row');call('field');call('row');go('drain')
 L('large');h('41be02000000');go('drain')
 L('io');h('41be03000000');go('drain')
 L('utf8');h('41be04000000');go('drain')
 L('csv');h('41be06000000')
 L('drain')
 h('8b7c2414 be01000000');call('mask');svc(8);h('83f802');z('draining')
 h('41be05000000');go('cleanup')
 L('draining');h('89442414')
 L('cleanup');h('488d7c2410');svc(7);h('4885c0');z('free_region');h('41be05000000')
 L('free_region');h('4889e7');svc(5);h('4885c0');z('finish');h('41be05000000')
 L('finish');h('8b7c2414 be02000000');call('mask');svc(8);h('83f803');z('finished')
 h('41be05000000');go('exit_status')
 L('finished');h('89442414 4585f6');nz('exit_status')
 # JSON: copy fixed literal labels, decimal conversion from checked counters.
 h('488dbc24a0000000')
 fields=('bytes','rows','fields','empty_fields','quoted_fields','min_columns','max_columns','ragged_rows')
 fragments=[(b'{' if i==0 else b',')+b'"'+n.encode()+b'":' for i,n in enumerate(fields)]+[b'}\n']
 for i,frag in enumerate(fragments):
  j('488d35','json.'+str(i));h('b9'+imm(len(frag))+' f3a4')
  if i<len(fields):h('488b4424'+f'{24+i*8:02x}');call('decimal')
 h('4889fa 488db424a0000000 4829f2 4989d7 bf01000000');svc(2)
 h('4c39f8');z('exit_status');h('41be03000000')
 L('exit_status');h('4489f7');go('exit')
 L('usage');h('bf01000000');go('exit')
 L('early_io');h('bf03000000');go('exit')
 L('early_life');h('bf05000000')
 L('exit');h('b83c000000 0f05 0f0b')
 # Helpers called with return address on stack, hence stack offsets +8.
 L('field');h('48ff442430 48ff442468 4585db');nz('field_nonempty')
 h('48ff442438')
 L('field_nonempty');h('4531d2 4531db c3')
 L('row');h('48ff442428 488b442468 48837c242801');nz('row_more')
 h('4889442448 4889442450 4889442460');go('row_done')
 L('row_more');h('483b442448');j('0f83','row_max');h('4889442448')
 L('row_max');h('483b442450');j('0f86','row_ragged');h('4889442450')
 L('row_ragged');h('483b442460');z('row_done');h('48ff442458')
 L('row_done');h('48c744246800000000 c3')
 L('mask');h('31d2 48837c240800');z('mask_fd');h('83ca01')
 L('mask_fd');h('837c2418ff');z('mask_done');h('83ca02')
 L('mask_done');h('c3')
 # RAX -> decimal ASCII, RDI destination; bounded stack scratch, unsigned divide.
 L('decimal');h('4883ec20 488d742420 b90a000000')
 L('digit');h('31d2 48f7f1 80c230 48ffce 8816 4885c0');nz('digit')
 h('488d4c2420 4829f1 f3a4 4883c420 c3')
 for i,frag in enumerate(fragments):L('json.'+str(i));a.b.extend(frag)
 return a.finish(),rs

def entries(raw):
 assert digest(raw).hex()==PIN
 magic,target,n,payload,res=struct.unpack_from('<8s4I',raw);assert (magic,target,n,res)==(b'PZCAT01\0',1,20,0)
 p=24+56*n;assert p+payload==len(raw);out={}
 for i in range(n):
  off=24+56*i;id,v,size,al,k,r=struct.unpack_from('<6I',raw,off);b=raw[p:p+size];p+=size
  assert r==0 and digest(b)==raw[off+24:off+56];out[id]=(v,b,al,k)
 assert p==len(raw);return out
def wire(cat,correct):
 tab=entries(cat);app,rs=caller(correct);cs=[(0,0,app,len(app),16,0)]
 for i in IDS:
  v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
 return b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rs),0,0,len(app),0)+cat+b''.join(struct.pack('<6I',i,v,len(b),m,al,k)+digest(b) for i,v,b,m,al,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+app
def patch(old,new):
 d=[i for i,(x,y) in enumerate(zip(old,new)) if x!=y];assert len(old)==len(new) and len(d)==1;i=d[0]
 return b'PZPAT01\0'+struct.pack('<4I',len(old),len(new),1,0)+digest(old)+digest(new)+struct.pack('<4I',i,1,1,0)+old+new[i:i+1]
def build(kit,out):
 cat=(kit/'catalogs/catalog.pzc').read_bytes();out.mkdir(parents=True,exist_ok=True);images=[]
 for v in (1,2):
  f=out/f'csv-profile-v{v}.pzs';f.write_bytes(wire(cat,v==2))
  r=subprocess.run([sys.executable,'-S',ROOT/'r27b/author.py','--kit',kit,'--version','2','build',f],check=True,capture_output=True);o=json.loads(r.stdout)
  b=base64.b64decode(o['image_b64'],validate=True);assert o['ok'] and not o['executed'] and not o['saved'] and o['sha256']==digest(b).hex()
  p=out/f'csv-profile-v{v}';p.write_bytes(b);p.chmod(0o755);images.append(b)
  print(p.name,len(b),digest(b).hex())
 for name,old,new in [('forward',*images),('reverse',*images[::-1])]:
  (out/(name+'.pzp')).write_bytes(patch(old,new))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kit',type=Path,required=True);p.add_argument('--out',type=Path,required=True);o=p.parse_args();build(o.kit.resolve(),o.out.resolve())
