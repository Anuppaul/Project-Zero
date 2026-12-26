"""External application oracle, native maintenance, isolation and real failure tests."""
import argparse,asyncio,base64,csv,errno,hashlib,io,itertools,json,os,random,re,shutil,struct,subprocess,sys,tempfile,time,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
FIELDS=('bytes','rows','fields','empty_fields','quoted_fields','min_columns','max_columns','ragged_rows')
PAT=re.compile(r'"(?:[^"]|"")*"|[^",\r\n]*')
def sha(b):return hashlib.sha256(b).hexdigest()
def b64(b):return base64.b64encode(b).decode('ascii')
def oracle(b):
 if len(b)>65536:return 2,b''
 try:s=b.decode('utf-8')
 except UnicodeError:return 4,b''
 if '\0' in s:return 6,b''
 # Independent regular-expression tokenization. Python csv decodes valid
 # records; blank physical rows are explicitly one empty field here.
 i=0;width=0;widths=[];quoted=0;empty=0
 while i<len(s):
  m=PAT.match(s,i);assert m is not None
  field=m.group();i=m.end();isq=field.startswith('"')
  if isq:
   quoted+=1;empty+=field=='""'
  else:empty+=not field
  width+=1
  if i==len(s):widths.append(width);break
  if s[i]==',':
   i+=1
   if i==len(s):widths.append(width+1);empty+=1
   continue
  if s.startswith('\r\n',i):i+=2
  elif s[i]=='\n':i+=1
  else:return 6,b''
  widths.append(width);width=0
 try:rows=list(csv.reader(io.StringIO(s,newline=''),strict=True))
 except csv.Error:raise AssertionError('oracle accepted but csv.reader rejected')
 rows=[r or [''] for r in rows]
 assert [len(r) for r in rows]==widths,(b[:100],rows,widths)
 assert sum(f=='' for r in rows for f in r)==empty
 values=(len(b),len(widths),sum(widths),empty,quoted,min(widths,default=0),max(widths,default=0),sum(w!=widths[0] for w in widths))
 return 0,(json.dumps(dict(zip(FIELDS,values)),separators=(',',':'))+'\n').encode()
def main(kit,fixtures,report):
 rows=[]
 def check(name,cond):
  assert cond,name;rows.append((name,'PASS'))
 v1=fixtures/'csv-profile-v1';v2=fixtures/'csv-profile-v2'
 def run(b,exe=v2,**kwargs):return subprocess.run([exe],input=b,capture_output=True,timeout=5,env={},**kwargs)
 def expect(name,b,exe=v2):
  p=run(b,exe);code,want=oracle(b);check(name,(p.returncode,p.stdout,p.stderr)==(code,want,b''))
 a,b=v1.read_bytes(),v2.read_bytes()
 check('exact one byte maintenance diff',len(a)==len(b) and sum(x!=y for x,y in zip(a,b))==1)
 flaw=b'""""\n'
 p=run(flaw,v1);check('observed v1 escaped quote defect',p.returncode==0 and json.loads(p.stdout)['empty_fields']==1)
 expect('v2 corrected escaped quote',flaw)
 for i,data in enumerate([b'',b'\n',b'\r\n',b'\n\n',b',',b',,',b'a',b'a,',b',a',b'a\n',b'a\r\n',b'a\nb\r\n',b'a,b\n,a\n',b'a\n,b,c\n,,\nx\n',b'""',b'"a,b"',b'"a\nb"',b'"a\rb"',b'"a\r\nb"',b'"a""b"',b'""""',b'"x"""',b'"",',b'\t, ',b'"a",b\n',b'"x" ',b' "x"',b'a"b',b'"',b'"x',b'"x"z',b'\r',b'a\r',b'a\rb',b'"x"\r',b'\0',b'"\0"',b'\xff',b'\xc0\x80',b'\xed\xa0\x80',b'\xf4\x90\x80\x80','বাংলা,東京,😀\r\n'.encode(),'é,é,\ufeff,\uffff\n'.encode(),b'a'*65536,b'a'*65537,b'\xff'*65537,b','*65536,b'\n'*65536,b'"'+b'a'*65534+b'"',b'"'+b'a'*65535,b'a'*65534+b'\r\n',b'"'+b'""'*32767+b'"','😀'.encode()*16384,b'\r\n'*32768]):
  expect(f'boundary-{i}',data)
 for n in range(5):
  for i,t in enumerate(itertools.product(b'a,"\r\n\x00',repeat=n)):expect(f'exhaustive-{n}-{i}',bytes(t))
 rng=random.Random(2405)
 alphabet=['a',' ','\t',',','"','\r','\n','é','😀','বাংলা','\u0301','\uffff']
 for i in range(256):
  # Generator supplies valid logical records and explicit quotes/escape.
  records=[]
  for _ in range(rng.randrange(1,8)):
   fields=[]
   for _ in range(rng.randrange(1,8)):
    s=''.join(rng.choice(alphabet) for _ in range(rng.randrange(0,12)))
    q=any(c in s for c in ',"\r\n') or rng.randrange(2)==0
    fields.append('"'+s.replace('"','""')+'"' if q else s)
   records.append(','.join(fields))
  sep=rng.choice(['\n','\r\n']);data=(sep.join(records)+(sep if rng.randrange(2) else '')).encode()
  assert oracle(data)[0]==0;expect(f'generated-valid-{i}',data)
 for i in range(256):
  data=bytes(rng.choice(b'a, "\r\n\0\xff\xc2\x80') for _ in range(rng.randrange(0,60)));expect(f'generated-mixed-{i}',data)
 for i in range(64):expect(f'raw-random-{i}',rng.randbytes(rng.randrange(0,512)))
 p=subprocess.run([v2,'extra'],input=b'',capture_output=True,timeout=5,env={});check('usage exit',p.returncode==1 and not p.stdout and not p.stderr)
 p=subprocess.run([v2],stdout=subprocess.PIPE,stderr=subprocess.PIPE,preexec_fn=lambda:os.close(0),timeout=5,env={});check('closed stdin',p.returncode==3 and not p.stdout and not p.stderr)
 with open('/dev/full','wb') as full:
  p=subprocess.run([v2],input=b'a',stdout=full,stderr=subprocess.PIPE,timeout=5,env={});check('real output ENOSPC',p.returncode==3 and not p.stderr)
 r,w=os.pipe();os.close(r)
 try:
  p=subprocess.run([v2],input=b'a',stdout=w,stderr=subprocess.PIPE,timeout=5,env={});check('real broken pipe EPIPE',p.returncode==3 and not p.stderr)
 finally:os.close(w)
 p=subprocess.Popen([v2],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={})
 chunks=[b'"a',b'""',b'b"',b',',b'\r',b'\n',b'x,',b'""']
 for chunk in chunks:p.stdin.write(chunk);p.stdin.flush();time.sleep(.002)
 p.stdin.close();out=p.stdout.read();err=p.stderr.read();p.wait(timeout=5)
 check('fragmented real pipe read',p.returncode==0 and out==oracle(b''.join(chunks))[1] and not err)
 spec=importlib.util.spec_from_file_location('r26f_test',ROOT/'r26f/test.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
 for name,n,arg,val,err,status in [('sigaction',13,0,13,errno.EPERM,3),('mmap',9,1,65537,errno.ENOMEM,3),('dup',72,1,1030,errno.EMFILE,3),('read',0,0,3,errno.EIO,3),('munmap',11,1,65537,errno.EPERM,5),('close',3,0,3,errno.EIO,5),('write',1,0,1,errno.EIO,3)]:
  p=run(b'a',preexec_fn=lambda:m.deny(n,arg,val,err));check('real syscall denial '+name,(p.returncode,p.stdout,p.stderr)==(status,b'',b''))
 # Native Core static strict inspection + representation round trip.
 for i,exe in [(1,a),(2,b)]:
  def core(op,data):return subprocess.run([kit/'bin/pz-core',op],input=data,capture_output=True,timeout=10,env={})
  p=core('inspect',exe);check(f'core strict inspect v{i}',p.returncode==0 and p.stdout[:8]==b'PZINSP01')
  p=core('encode',exe);q=core('decode',p.stdout);check(f'core representation v{i}',p.returncode==0 and q.returncode==0 and q.stdout==exe)
  # ELF headers and no dynamic loader/NEEDED: only canonical load and GNU_STACK.
  n=struct.unpack_from('<H',exe,56)[0];types=[struct.unpack_from('<I',exe,64+56*j)[0] for j in range(n)]
  check(f'ELF no interpreter/dynamic v{i}',1 in types and 2 not in types and 3 not in types)
 for name,old,new in [('forward',a,b),('reverse',b,a)]:
  patch=fixtures/(name+'.pzp')
  q=subprocess.run([sys.executable,'-S',ROOT/'r27b/author.py','--kit',kit,'--version','2','repair',patch,'--before',sha(old),'--after',sha(new)],capture_output=True,check=True)
  r=json.loads(q.stdout);check(name+' native gateway patch',r['ok'] and not r['executed'] and base64.b64decode(r['image_b64'])==new)
 with tempfile.TemporaryDirectory(prefix='r24e-test-',dir=ROOT) as d:
  t=Path(d);j=t/'isolated';j.mkdir(mode=0o700);shutil.copy(v2,j/'csv-profile');shutil.copy(kit/'bin/pz-sdk',j/'pz-sdk');shutil.copy(kit/'bin/pz-core',j/'pz-core')
  def iso(name,args=(),data=b''):return subprocess.run([shutil.which('unshare'),'-Urnpf','--kill-child',shutil.which('chroot'),str(j),'/'+name,*args],input=data,capture_output=True,timeout=20,env={})
  req=(fixtures/'csv-profile-v2.pzs').read_bytes();p=iso('pz-sdk',('361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105',),req);check('no-library chroot exact native rebuild',p.returncode==0 and p.stdout==b)
  for i,data in enumerate([b'',b'a,b\r\n"",x\n',b'""""',b'bad\r',b'\xff',b','*65536,b'a'*65537,'বাংলা,😀\n'.encode()]):
   p=iso('csv-profile',data=data);code,want=oracle(data);check(f'chroot execution {i}',(p.returncode,p.stdout,p.stderr)==(code,want,b''))
  check('no procfs or shared libraries',set(x.name for x in j.iterdir())=={'csv-profile','pz-sdk','pz-core'})
  asyncio.run(mcp(kit,fixtures,t/'saved',a,b,check))
 with report.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(['case','status']);w.writerows(rows)
 print(len(rows),'case groups PASS')
async def mcp(kit,fixtures,out,a,b,check):
 from mcp import ClientSession,StdioServerParameters
 from mcp.client.stdio import stdio_client
 out.mkdir(mode=0o700)
 async with stdio_client(StdioServerParameters(command=sys.executable,args=[str(ROOT/'r27b/server.py'),'--kit',str(kit),'--out',str(out)])) as (rd,wr):
  async with ClientSession(rd,wr) as c:
   await c.initialize()
   async def invoke(name,args):
    res=await c.call_tool('pz_author_v2_'+name,args);assert not res.isError
    return res.structuredContent or json.loads(res.content[0].text)
   built=await invoke('build',{'request_b64':b64((fixtures/'csv-profile-v2.pzs').read_bytes())});check('actual MCP native build',built['ok'] and base64.b64decode(built['image_b64'])==b and not built['executed'] and not built['saved'])
   v=await invoke('validate',{'image_b64':built['image_b64']});check('actual MCP inspect',v['ok'] and v['sha256']==sha(b))
   r=await invoke('repair',{'patch_b64':b64((fixtures/'forward.pzp').read_bytes()),'before_sha256':sha(a),'after_sha256':sha(b)});check('actual MCP native patch',r['ok'] and base64.b64decode(r['image_b64'])==b)
   check('MCP no implicit publication',not list(out.iterdir()))
   s=await invoke('save',{'image_b64':r['image_b64'],'sha256':sha(b)});f=out/(sha(b)+'.elf');check('MCP explicit exact mode0600',s['ok'] and s['saved'] and not s['executed'] and f.read_bytes()==b and f.stat().st_mode&0o777==0o600)
   s=await invoke('save',{'image_b64':r['image_b64'],'sha256':sha(b)});check('MCP duplicate refused',not s['ok']);f.unlink()
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--kit',type=Path,required=True);p.add_argument('--fixtures',type=Path,default=R/'fixtures');p.add_argument('--report',type=Path,required=True);o=p.parse_args();main(o.kit.resolve(),o.fixtures.resolve(),o.report)
