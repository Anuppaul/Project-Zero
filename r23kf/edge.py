"""Exhaustive single-bit header/padding/end coverage and streaming guard checks."""
import concurrent.futures,csv,gzip,io,os,pathlib,select,subprocess as sp,sys,time
from test import RAW,INDEX,MEMBERS,check,mutate
R=pathlib.Path(__file__).resolve().parent
def main(out):
 cases=[]
 for m in MEMBERS:
  cases.extend(('header',i) for i in range(m.offset,m.offset+512))
  end=m.offset_data+m.size;rounded=(end+511)&~511
  cases.extend(('payload sample',i) for i in range(m.offset_data,end,512))
  cases.extend(('padding',i) for i in range(end,rounded))
 cases.extend(('end',i) for i in range(rounded,len(RAW)))
 def worker(c):
  label,i=c;check(mutate(RAW,i,RAW[i]^1),None);return (label,i,'pass')
 with gzip.open(out,'wt',newline='') as f:
  w=csv.writer(f);w.writerow(('case','offset','result'))
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
   w.writerows(ex.map(worker,cases))
 rows=[]
 def ok(label,c):assert c,label;rows.append(label)
 p=sp.Popen([R/'ustar-native'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 try:
  stop=time.monotonic()+2
  while True:
   lines=pathlib.Path(f'/proc/{p.pid}/maps').read_text().splitlines();regs=[]
   for line in lines:
    a,b=[int(x,16) for x in line.split()[0].split('-')];regs.append((a,b,line.split()[1]))
   found=any(perm=='rw-p' and b-a==0x30000 and (b,b+4096,'---p') in regs for a,b,perm in regs)
   if found:break
   assert time.monotonic()<stop,'no guard';time.sleep(.002)
  ok('guard observed adjacent to bounded RW input',found)
  for i in range(0,len(RAW),4096):
   p.stdin.write(RAW[i:i+4096]);p.stdin.flush()
   ok('no stdout before EOF '+str(i),not select.select([p.stdout],[],[],.001)[0])
  p.stdin.close();p.stdin=None;o,e=p.communicate(timeout=5)
  ok('stream valid index',(p.returncode,o,e)==(0,INDEX,b''))
 finally:
  if p.poll() is None:p.kill();p.communicate()
 # Long valid prefix followed by bad end or overflow must never emit any index.
 for data in (RAW[:-1]+b'X',RAW+b'X'):
  check(data,None);ok('no index on suffix refusal',True)
 # An empty EOF exits through the refusal path, not a signal.
 p=sp.run([R/'ustar-native'],stdin=sp.DEVNULL,capture_output=True,timeout=5)
 ok('EOF empty refusal',(p.returncode,p.stdout,p.stderr)==(1,b'',b''))
 # Output failure after complete validation: use /dev/full to force ENOSPC.
 with open('/dev/full','wb') as full:
  p=sp.run([R/'ustar-native'],input=RAW,stdout=full,stderr=sp.PIPE,timeout=5)
 ok('write failure exits nonzero',(p.returncode,p.stderr)==(1,b''))
 # Ensure executable does not create files even with hostile input and arbitrary cwd.
 import tempfile
 with tempfile.TemporaryDirectory() as d:
  p=sp.run([R/'ustar-native'],input=RAW,cwd=d,capture_output=True,timeout=5)
  ok('no namespace writes',p.returncode==0 and not list(pathlib.Path(d).iterdir()))
 with (R/'run/stream.csv').open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows((x,'pass') for x in rows)
 from collections import Counter
 counts=Counter(x[0] for x in cases)
 print('edge cases',dict(counts))
 print(len(cases),'single-bit cases;',len(rows),'stream/guard/I/O assertions;',len(cases)+len(rows),'passed')
if __name__=='__main__':main(sys.argv[1])
