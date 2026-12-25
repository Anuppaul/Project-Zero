"""Independent file/journal and receipt oracle; real native children in isolated chroot."""
import csv,hashlib,os,random,struct,subprocess as sp,sys,tarfile,tempfile,signal,fcntl,time
from pathlib import Path
from layout import R,build
from catalog import archived,profile_entries
from byte_layout import elf
PIN='b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'
def req(src,dst,k):return struct.pack('<8sQQQ',b'PZMIRR01',src,dst,k)
def crc(data):
 c=0xffffffff
 for b in data:
  c^=b
  for _ in range(8):c=(c>>1)^(0x82f63b78 if c&1 else 0)
 return c^0xffffffff
def record(g,k,data):
 b=bytearray(4096);struct.pack_into('<QI4sQII',b,0,g,1,b'PZT1',k,0xffffffff if data is None else len(data),0)
 if data is not None:b[32:32+len(data)]=data
 struct.pack_into('<I',b,4092,crc(b[:4092]));return bytes(b)
def snapshot(records):return b'PZTV1\0\0\0'+struct.pack('<Q',len(records))+b''.join(records)
def receipt(b):
 h=14695981039346656037
 for x in b:h=((h^x)*1099511628211)&0xffffffffffffffff
 return struct.pack('<QQ',len(b),h)+b
def main(out):
 rows=[]
 def ok(name,kind='isolated native workflow'):rows.append((name,kind,'PASS'))
 def expect(p,code=0,stdout=b''):
  assert (p.returncode,p.stdout,p.stderr)==(code,stdout,b''),(p.args,p.returncode,p.stdout[:80],p.stderr[:200],code,stdout[:80])
 req_bytes,image=build();assert (R/'fixtures/mirror.pzs').read_bytes()==req_bytes and (R/'fixtures/mirror.elf').read_bytes()==image
 assert hashlib.sha256(req_bytes[40:40+struct.unpack_from('<I',req_bytes,12)[0]]).hexdigest()==PIN;ok('exact independent layout and pinned R26-B catalog','byte oracle')
 with tempfile.TemporaryDirectory() as td:
  j=Path(td)/'jail';j.mkdir()
  def install(path,b,mode=0o700):
   p=j/path;p.parent.mkdir(exist_ok=True);p.write_bytes(b);p.chmod(mode);return p
  a=archived()
  for n in ('bin/store-get','bin/store-commit','bin/store-check','bin/store-snapshot','bin/local-exchange','lib/network-sdk-v1.0.bin','lib/network-sdk-v1.1.bin'):
   install(n,a[n],profile_entries()[n]["mode"]);assert (j/n).read_bytes()==a[n] and ((j/n).stat().st_mode&0o777)==profile_entries()[n]["mode"];ok('exact packaged '+n,'R23-A archive hash and mode oracle')
  for n in ('src','dst','other','empty','corrupt'):(j/n).mkdir(mode=0o700)
  install('sdk',(R.parent/'r26a/pz-sdk').read_bytes());install('core',(R.parent/'r25g/pz-core').read_bytes())
  def iso(exe,args=(),data=b'',fds=()):
   return sp.run(['unshare','-Urnpf','--kill-child','chroot',j,'/'+exe,*args],input=data,capture_output=True,timeout=15,pass_fds=tuple(fds))
  expect(iso('sdk',[PIN],req_bytes),stdout=image);install('mirror',image);ok('unchanged SDK native build exact','isolated native SDK')
  p=iso('core',['inspect'],image);assert p.returncode==0;ok('Core strict inspection','isolated Core')
  p=iso('core',['encode'],image);assert p.returncode==0;expect(iso('core',['decode'],p.stdout),stdout=image);ok('Core exact representation','isolated Core')
  def store(which,d,data=b'',code=0,expected=b''):
   expect(iso('bin/store-'+which,[d],data),code,expected)
  args=['/bin/store-get','/bin/local-exchange','/bin/store-commit','/lib/network-sdk-v1.0.bin','/src','/dst']
  def mirror(label,data,code=0,expected=b'',changes=None,fds=()):
   ar=args.copy()
   if changes:
    for i,v in changes.items():ar[i]=v
   expect(iso('mirror',ar,data,fds),code,expected);ok(label)
  rng=random.Random(2603)
  values=[(1,b''),(2,b'abc'),(3,bytes(range(240))),(2,b'updated\0\xff'),(2**64-1,b'max ID')]+[(i+10,bytes(rng.randrange(256) for _ in range(rng.randrange(241)))) for i in range(20)]
  src=[];dst=[]
  for g,(k,b) in enumerate(values,1):
   r=record(g,k,b);store('commit','/src',r);src.append(r)
   # Alternate both exact image versions and keep independent destination journal.
   v=g%2;mirror(f'round trip generation {g} v1.{v}',req(g,g,k),expected=receipt(b),changes={3:f'/lib/network-sdk-v1.{v}.bin'})
   dst.append(r);assert (j/'dst/versions.pzt').read_bytes()==snapshot(dst);store('get','/dst',struct.pack('<QQ',g,k),expected=b);ok(f'exact destination journal and historical read {g}','independent OS and record oracle')
  assert (j/'src/versions.pzt').read_bytes()==snapshot(src);ok('source journal never modified','byte oracle')
  # Latest and older generation; empty value preserved; destination ID may be overwritten at a new generation.
  for index,(sg,k,b) in enumerate([(2**64-1,2,b'updated\0\xff'),(2,2,b'abc'),(1,1,b'')],len(dst)+1):
   mirror(f'select historical/latest {index}',req(sg,index,k),expected=receipt(b));dst.append(record(index,k,b))
  before=snapshot(dst);assert (j/'dst/versions.pzt').read_bytes()==before
  g=len(dst)+1
  for label,data in [('truncated',req(1,g,1)[:-1]),('trailing',req(1,g,1)+b'x'),('bad magic',b'BADMAGIC'+req(1,g,1)[8:]),('source zero',req(0,g,1)),('source oversized',req(257,g,1)),('dest zero',req(1,0,1)),('dest oversized',req(1,257,1)),('zero id',req(1,g,0))]:
   mirror(label,data,1)
  expect(iso('mirror',args[:-1],req(1,g,1)),1);ok('wrong argc')
  mirror('relative path refused',req(1,g,1),1,changes={3:'lib/network-sdk-v1.0.bin'})
  mirror('same directory identity refused',req(1,g,1),1,changes={5:'/src'})
  (j/'alias').symlink_to('src',target_is_directory=True);mirror('alias identity refused',req(1,g,1),1,changes={5:'/alias'})
  mirror('missing source directory',req(1,g,1),11,changes={4:'/absent'})
  mirror('missing destination directory',req(1,g,1),31,changes={5:'/absent'})
  mirror('missing source object',req(1,g,9999),14)
  mirror('empty source store',req(1,g,1),14,changes={4:'/empty'})
  tomb=record(len(src)+1,2,None);store('commit','/src',tomb);src.append(tomb);mirror('latest tombstone missing',req(2**64-1,g,2),14)
  (j/'corrupt/versions.pzt').write_bytes(b'corrupt');mirror('corrupt source refused',req(1,g,1),11,changes={4:'/corrupt'})
  bad=bytearray(a['lib/network-sdk-v1.0.bin']);bad[-1]^=1;install('lib/bad.bin',bad);mirror('mutated network image refused',req(1,g,1),23,changes={3:'/lib/bad.bin'})
  mirror('missing network image refused',req(1,g,1),23,changes={3:'/missing'})
  mirror('source exec failure',req(1,g,1),19,changes={0:'/missing'})
  mirror('network exec failure',req(1,g,1),29,changes={1:'/missing'})
  mirror('commit exec failure',req(1,g,1),39,changes={2:'/missing'})
  # Actual native child signal, malformed success, and commit-success without a record.
  install('sigill',elf(bytes.fromhex('0f0b')));mirror('network child signal',req(1,g,1),29,changes={1:'/sigill'})
  install('noop',elf(bytes.fromhex('31ff b83c000000 0f05')))
  mirror('network malformed success',req(1,g,1),29,changes={1:'/noop'})
  # Test-only literal stdout stub, no compiler and no replacement of deployed tools.
  def stub(name,data):
   code=bytes.fromhex('bf01000000 488d3510000000 ba')+struct.pack('<I',len(data))+bytes.fromhex('b801000000 0f05 31ff b83c000000 0f05')
   # RIP after lea is offset 12; attached data begins after the literal code.
   code=code[:8]+struct.pack('<i',len(code)-12)+code[12:]
   install(name,elf(code+data));expect(iso(name),stdout=data);ok("test stub output exact "+name,"isolated test fixture oracle")
  stub('wronghash',receipt(b'abc')[:8]+b'\0'*8+b'abc')
  stub('wrongbody',receipt(b'xyz'))
  stub('overreceipt',receipt(b'abc')+b'x')
  stub('oversource',b'x'*241)
  mirror('receipt hash mismatch',req(2,g,2),29,changes={1:'/wronghash'})
  mirror('receipt body mismatch',req(2,g,2),29,changes={1:'/wrongbody'})
  mirror('receipt trailing bytes refused',req(2,g,2),29,changes={1:'/overreceipt'})
  mirror('source output above 240 refused',req(1,g,1),19,changes={0:'/oversource'})
  mirror('commit falsely reports success; readback refuses',req(1,g,1),44,changes={2:'/noop'})
  # Genuine store generation conflict and destination corruption.
  mirror('destination generation conflict',req(1,g-1,1),35)
  mirror('destination future generation conflict',req(1,g+1,1),35)
  mirror('corrupt destination refused',req(1,g,1),31,changes={5:'/corrupt'})
  assert (j/'dst/versions.pzt').read_bytes()==before;ok('all rejected workflows preserve existing destination','independent byte oracle')
  # Extra inherited fd is unavailable inside child: fixture checks fcntl(99,F_GETFD) returns EBADF, exits 3 if closed else 2.
  install('fdcheck',elf(bytes.fromhex('bf63000000 be01000000 b848000000 0f05 4883f8f7 7507 bf03000000 eb05 bf02000000 b83c000000 0f05')))
  fd=os.open(j/'dst',os.O_RDONLY|os.O_DIRECTORY)
  try:
   os.dup2(fd,99);mirror('child extra FD closed before exec',req(1,g,1),23,changes={1:'/fdcheck'},fds=[99])
  finally:os.close(99);os.close(fd)
  # Valid retry after failure; old record remains intact.
  mirror('retry after errors',req(2,g,2),expected=receipt(b'abc'));dst.append(record(g,2,b'abc'))
  # Actual simultaneous optimistic generation race: exactly one commits.
  raceargs=['unshare','-Urnpf','--kill-child','chroot',j,'/mirror',*args]
  procs=[sp.Popen(raceargs,stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE) for _ in range(2)]
  for p in procs:p.stdin.write(req(2,g+1,2));p.stdin.close();p.stdin=None
  results=[(p,*p.communicate(timeout=15)) for p in procs]
  assert sorted(p.returncode for p,_,_ in results)==[0,35] and all(o==(receipt(b'abc') if p.returncode==0 else b'') and not e for p,o,e in results)
  dst.append(record(g+1,2,b'abc'));ok('real simultaneous destination generation race','native independent child processes')
  store('check','/dst');store('snapshot','/dst',expected=snapshot(dst));assert (j/'src/versions.pzt').read_bytes()==snapshot(src);ok('final source and destination exact snapshots','independent record oracle')
  # R26-B retained bytes selected by same unchanged catalog.
  p=iso('sdk',[PIN],(R.parent/'r26b/fixtures/relay.pzs').read_bytes());expect(p,stdout=(R.parent/'r26b/fixtures/relay.elf').read_bytes());ok('R26-B relay exact compatibility','frozen selector')
 with open(out,'w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main(sys.argv[1])
