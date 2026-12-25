"""AI-authored literal x86-64 LogCount instructions. Only byte packing/fixups."""
from byte_layout import *
import sys,json,hashlib
def layout(v2=False):
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);jae=lambda s:j('0f83',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 # stack frame: 5 u64 counters (info/warn/error/debug/other), prefix length, 6 prefix bytes, output buffer, 4 KiB input.
 h('48833c2401');nz('bad');h('4881ec00200000 4989e4 fc 4c89e7 31c0 b908000000 f348ab')
 L('read');h('31ff 498db42400100000 ba00100000');sc(0);h('4883f8fc');z('read');h('4885c0');j('0f88','bad');z('eof')
 h('4d8dac2400100000 4d8d740500') # r13=input base, r14=r13+rax
 L('byte');h('4d39f5');z('read');h('410fb64500 49ffc5 3c0a');z('line')
 h('418b4c2428 83f906');jae('byte');h('4188440c30 41ff442428');go('byte')
 L('line');call('classify');go('byte')
 L('eof');h('41837c242800');z('report');call('classify')
 L('report');h('498dbc2400010000')
 for name,off in [('info',0),('warn',8),('error',16),*([('debug',24)] if v2 else []),('other',32)]:
  j('488d35','label.'+name);h('b9'+imm(len(name)+1)+' f3a4')
  h('498b8424'+imm(off));call('decimal');h('b00a aa')
 h('498db42400010000 4889fa 4829f2 4989f5 4989d6')
 L('write');h('4d85f6');z('ok');h('bf01000000 4c89ee 4c89f2');sc(1);h('4883f8fc');z('write');h('4885c0');j('0f8e','bad');h('4901c5 4929c6');go('write')
 L('ok');h('31ff');go('exit')
 L('bad');h('bf01000000')
 L('exit');sc(60);h('0f0b')
 # Classification checks only the retained prefix, no access beyond prefix length.
 L('classify');h('41837c242805');jb('other')
 h('41817c2430494e464f');nz('warn');h('41807c243420');z('info')
 L('warn');h('41817c24305741524e');nz('six');h('41807c243420');z('count.warn')
 L('six');h('41837c242806');jb('other');h('41817c24304552524f');nz('debug' if v2 else 'other')
 h('6641817c24345220');z('count.error')
 if v2:
  L('debug');h('41817c243044454255');nz('other');h('6641817c24344720');z('count.debug')
 L('other');h('498344242001');go('count.done')
 L('info');h('4983042401');go('count.done')
 L('count.warn');h('498344240801');go('count.done')
 L('count.error');h('498344241001');go('count.done')
 if v2:L('count.debug');h('498344241801')
 L('count.done');jb('bad');h('41c744242800000000 c3')
 # Unsigned decimal formatting, RAX input, RDI destination.
 L('decimal');h('31c9 bb0a000000')
 L('digit');h('31d2 48f7f3 80c230 52 48ffc1 4885c0');nz('digit')
 L('digits');h('58 aa 48ffc9');nz('digits');h('c3')
 for name in ('info','warn','error','other',*(['debug'] if v2 else [])):L('label.'+name);a.b.extend(name.encode()+b'=')
 return elf(a.finish())
def manifest(b):
 # Literal representation only; split at zero runs or 64-byte boundaries; no executable/dictionary macros.
 records=[];i=0
 while i<len(b):
  if b[i]==0:
   j=i
   while j<len(b) and b[j]==0:j+=1
   if j-i>=4:records.append('z'+str(j-i));i=j;continue
  j=min(i+64,len(b));records.append('h'+b[i:j].hex());i=j
 return {'version':'PZ-BGF/1','target':'linux-x86_64-elf','size':len(b),'records':records}
if __name__=='__main__':
 p=Path(sys.argv[1]);p.mkdir(parents=True,exist_ok=True)
 for name,v2 in [('logcount-v1',False),('logcount-v2',True)]:
  b=layout(v2);(p/(name+'.json')).write_text(json.dumps(manifest(b),indent=2)+'\n');print(name,len(b),hashlib.sha256(b).hexdigest())
