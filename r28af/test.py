"""Independent semantic oracle, real consumers and sealed publisher admission."""
if not __debug__:raise RuntimeError('Assertions required')
import hashlib,itertools,json,os,random,stat,struct,subprocess as sp,sys,tempfile,importlib.util
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
s=importlib.util.spec_from_file_location('strict_test',ROOT/'r28ae/test.py')
AE=importlib.util.module_from_spec(s);s.loader.exec_module(AE)
P,D,E,AD=AE.P,AE.D,AE.E,AE.AD
sha=lambda b:hashlib.sha256(b).digest()
def envelope(raw,mode,version=3):
 return struct.pack('<8s6I',b'PZWRCP03' if version==3 else b'PZWRCP02',version,int(mode=='profile'),0,0,len(raw),0)+sha((ROOT/'r28ae/fixtures/strict-v8.elf').read_bytes())+sha((ROOT/('r28x/fixtures/inventory-summary.elf' if mode=='summary' else 'r24e/fixtures/csv-profile-v2')).read_bytes())+sha(raw)+raw
def oracle(raw,mode):
 try:d=json.loads(raw)
 except (ValueError,UnicodeError):return False
 if type(d) is not dict or P.jsonline(d)!=raw:return False
 isnum=lambda v:type(v) is int and 0<=v<=999999
 if mode=='profile':
  keys=('bytes','rows','fields','empty_fields','quoted_fields','min_columns','max_columns','ragged_rows')
  if tuple(d)!=keys or not all(map(isnum,d.values())):return False
  n=d['rows'];return n<=3120 and d==P.profile([None]*n)
 if tuple(d)!=('rows','first','last','min','max') or not isnum(d['rows']) or d['rows']>3120:return False
 n=d['rows']
 if n==0:return all(d[x] is None for x in ('first','last','min','max'))
 if not all(type(d[x]) is list and len(d[x])==3 and all(map(isnum,d[x])) for x in ('first','last','min','max')):return False
 for f,l,lo,hi in zip(d['first'],d['last'],d['min'],d['max']):
  if not lo<=f<=hi or not lo<=l<=hi:return False
  if n==1:
   if not f==l==lo==hi:return False
  elif len({lo,hi}-{f,l})>n-2:return False
 return True
def check(exes,raw,mode,want=None):
 if want is None:want=oracle(raw,mode)
 assert oracle(raw,mode)==want,(raw,mode,want)
 AE.inspect(exes/'inspect-v3.elf',envelope(raw,mode),raw if want else None)
def expected(exes,path,mode,rows):
 raw=P.jsonline(P.summary(rows) if mode=='summary' else P.profile(rows));want=envelope(raw,mode)
 f=path/'result';assert list(path.iterdir())==[f] and f.read_bytes()==want and stat.S_IMODE(f.stat().st_mode)==0o600 and f.stat().st_nlink==1
 return raw,want
def producer_cases(exes,mode):
 rng=random.Random(2806)
 cases=[[],[(0,0,0)],[(999999,999999,999999)],[(0,999999,1),(999999,0,10)],[(1,2,3)]*3120,[(i%1000000,(i*99)%1000000,999999-i) for i in range(3120)]]
 for n in (2,3,4,5,9,10,99,100,101,999,1000,3119):cases.append([tuple(rng.randrange(1000000) for _ in range(3)) for _ in range(n)])
 for _ in range(40):cases.append([tuple(rng.randrange(1000000) for _ in range(3)) for _ in range(rng.randrange(1,80))])
 consumer=ROOT/('r28x/fixtures/inventory-summary.elf' if mode=='summary' else 'r24e/fixtures/csv-profile-v2')
 for rows in cases:
  data=b''.join(('%06d,%06d,%06d\n'%row).encode() for row in rows)
  z=sp.run([str(consumer)],input=data,capture_output=True,timeout=5)
  raw=P.jsonline(P.summary(rows) if mode=='summary' else P.profile(rows))
  assert (z.returncode,z.stdout,z.stderr)==(0,raw,b''),(mode,len(rows),z.returncode,z.stderr)
  check(exes,raw,mode,True)
 return len(cases)
def inspector_cases(exes):
 rows=[]
 def ok(n):rows.append(n);print(n,flush=True)
 for mode in ('summary','profile'):
  n=producer_cases(exes,mode);ok(f'{mode} {n} real consumer reports including 0 and 3120 rows')
 for n in range(1,6):
  possible={(s[0],s[-1],min(s),max(s)) for s in itertools.product(range(3),repeat=n)}
  for f,l,lo,hi in itertools.product(range(3),repeat=4):
   d=dict(rows=n,first=[f,0,0],last=[l,0,0],min=[lo,0,0],max=[hi,0,0])
   check(exes,P.jsonline(d),'summary',(f,l,lo,hi) in possible)
  ok(f'summary rows={n} exhaustive 81 scalar endpoint/extrema tuples')
 for n in (0,1,2,3,9,10,99,100,999,1000,3119,3120):
  d=P.profile([None]*n);check(exes,P.jsonline(d),'profile',True)
  for key,value in d.items():
   for bad in (-1,True,1000000,value+1):
    v=dict(d);v[key]=bad;check(exes,P.jsonline(v),'profile',False)
 ok('profile arithmetic and integer bounds 384 field mutations plus 12 valid boundaries')
 for mode in ('summary','profile'):
  raw=P.jsonline(P.summary([(3,2,1),(5,4,3),(4,3,2)]) if mode=='summary' else P.profile([None]*3))
  for i in range(len(raw)):
   check(exes,raw[:i],mode,False)
   for byte in (0,32,127,128,255):
    v=bytearray(raw);v[i]=byte;check(exes,bytes(v),mode)
  for suffix in (b' ',b'\n',b'\0',b'{}',b'0'):check(exes,raw+suffix,mode,False)
  variants=[b' '+raw,raw.replace(b':',b': ',1),raw.replace(b'3',b'03',1),raw.replace(b'3',b'3.0',1),raw.replace(b'3',b'3e0',1),raw.replace(b'3',b'-3',1),raw.replace(b'3',b'1000000',1),raw.replace(b'3',b'99999999999999999999',1)]
  for v in variants:check(exes,v,mode,False)
  d=json.loads(raw);r=dict(reversed(list(d.items())));check(exes,P.jsonline(r),mode,False)
  check(exes,raw.replace(b'{',b'{"rows":0,',1),mode,False)
  ok(mode+' every truncation and five per-byte substitutions rehashed; canonical grammar mutations')
  b=envelope(raw,mode)
  for i in range(len(b)):
   v=bytearray(b);v[i]^=128;AE.inspect(exes/'inspect-v3.elf',bytes(v))
  AE.inspect(exes/'inspect-v3.elf',envelope(raw,mode,2))
  AE.inspect(ROOT/'r28ae/fixtures/inspect-v2.elf',b)
  for bad in (b'not a report\n',b'{}\n'):
   AE.inspect(ROOT/'r28ae/fixtures/inspect-v2.elf',envelope(bad,mode,2),bad)
   check(exes,bad,mode,False)
  ok(mode+' integrity mutations, domain separation and v2 semantic limitation')
 for n in (3121,999999):
  for mode in ('summary','profile'):
   d=dict(rows=n,first=[0,0,0],last=[0,0,0],min=[0,0,0],max=[0,0,0]) if mode=='summary' else dict(bytes=21*n,rows=n,fields=3*n,empty_fields=0,quoted_fields=0,min_columns=3,max_columns=3,ragged_rows=0)
   check(exes,P.jsonline(d),mode,False)
 ok('both selectors reject rows above 3120')
 # Empty report field shape and impossible extrema.
 for k in ('first','last','min','max'):
  d=P.summary([]);d[k]=[0,0,0];check(exes,P.jsonline(d),'summary',False)
  d=P.summary([(0,0,0)]);d[k]=None;check(exes,P.jsonline(d),'summary',False)
 ok('summary null/nonempty shape mismatches')
 return rows
def workflow(exes,mode,case):
 with tempfile.TemporaryDirectory() as tmp:
  d=Path(tmp);fd=os.open(d,os.O_RDONLY|os.O_DIRECTORY);p=a=None
  try:
   exe=exes/('receipt-v3-probe.elf' if case=='probe' else 'receipt-v3.elf')
   p,a=P.launch(exe,fd,mode,name='result',preexec=AE.deny(21) if case=='failure' else None)
   D.setup(a);P.nofile(d)
   if case in ('normal','failure'):
    E.action(a,435,94,AE.IDLE)
    E.action(a,status=AE.FAILED if case=='failure' else AE.OK)
    P.nofile(d)
   D.wm(a);P.finish(p,3 if case=='probe' else 5 if case=='failure' else 0)
   if case in ('probe','failure'):P.nofile(d);return
   raw,want=expected(exes,d,mode,[] if case=='empty' else [(1,0,0)])
   AE.inspect(exes/'inspect-v3.elf',want,raw)
   P.resync(exe,fd,'result',want.hex())
   P.resync(ROOT/'r28ae/fixtures/receipt-v2.elf',fd,'result',want.hex(),9)
   P.resync(exe,fd,'result',envelope(raw,mode,2).hex(),9)
   assert (d/'result').read_bytes()==want
   # Malformed semantic receipt with correct hash and exact on-disk bytes.
   bad=envelope(b'{}\n',mode);q=d/'bad';q.write_bytes(bad);q.chmod(0o600);before=q.stat()
   P.resync(exe,fd,'bad',bad.hex(),9)
   assert q.read_bytes()==bad and q.stat().st_ino==before.st_ino
  finally:P.cleanup(p,a);os.close(fd)
def main(exes,report):
 AD.B.setup_loopback();rows=inspector_cases(exes)
 for mode in ('summary','profile'):
  for case in ('empty','normal','failure','probe'):
   workflow(exes,mode,case);n=f'{mode} sealed {case}: exact disposition';rows.append(n);print(n,flush=True)
 report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
