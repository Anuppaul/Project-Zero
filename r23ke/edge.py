"""External exhaustive small-member substitutions and live guard/stream checks."""
import csv,os,pathlib,select,subprocess as sp,sys,time
from test import compress,hand_dynamic,oracle,F
R=pathlib.Path(__file__).resolve().parent
rows=[]
def ok(label,cond,detail=''):
 assert cond,(label,detail);rows.append((label,'pass'))
def main(out):
 for name,data in [('stored',compress(b'abc',0)),('fixed',compress(b'abc'*40,1)),('dynamic',hand_dynamic('empty-dist'))]:
  for i in range(len(data)):
   for v in range(256):
    candidate=data[:i]+bytes([v])+data[i+1:];want=oracle(candidate)
    p=sp.run([R/'gunzip-native'],input=candidate,capture_output=True,timeout=3)
    expected=(0,want,b'') if want is not None else (1,b'',b'')
    ok('exhaustive '+name,(p.returncode,p.stdout,p.stderr)==expected,(i,v,p.returncode))
 # Observe mmap guard layout while blocked on stdin; no explicit output before EOF.
 p=sp.Popen([R/'gunzip-native'],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE)
 try:
  deadline=time.monotonic()+2
  while True:
   lines=pathlib.Path(f'/proc/{p.pid}/maps').read_text().splitlines()
   regions=[]
   for line in lines:
    parts=line.split();start,end=[int(x,16) for x in parts[0].split('-')]
    regions.append((start,end,parts[1],len(parts)==5))
   guards=[(a,b) for a,b,perm,anon in regions if anon and perm=='---p' and b-a==4096]
   pairs=[(a,b) for a,_ in guards for b,_ in guards if b-a==0x401000]
   if pairs:break
   assert time.monotonic()<deadline,'guard mapping not observed';time.sleep(.002)
  first,second=pairs[0]
  ok('two observed guard pages',True)
  ok('exact guarded output range',any(a==first+4096 and b==second and perm=='rw-p' for a,b,perm,anon in regions))
  ok('bounded guarded input and context',any(b==first and b-a==0x403000 and perm=='rw-p' for a,b,perm,anon in regions))
  data=F.read_bytes()
  # Feed slowly enough to observe blocked and reject early stdout.
  for i in range(0,len(data),4096):
   p.stdin.write(data[i:i+4096]);p.stdin.flush()
   ok('no output before EOF',not select.select([p.stdout],[],[],.002)[0])
  p.stdin.close();p.stdin=None;o,e=p.communicate(timeout=5)
  ok('valid streaming input exact output',(p.returncode,o,e)==(0,oracle(data),b''))
 finally:
  if p.poll() is None:p.kill();p.communicate()
 # Valid prefix followed by bad checksum must not leak decoded bytes.
 corrupted=data[:-1]+bytes([data[-1]^1])
 p=sp.run([R/'gunzip-native'],input=corrupted,capture_output=True,timeout=5)
 ok('checksum refusal emits no prefix',(p.returncode,p.stdout,p.stderr)==(1,b'',b''))
 with open(out,'w',newline='') as f:
  w=csv.writer(f);w.writerow(('assertion','result'));w.writerows(rows)
 print(len(rows),'exhaustive/guard/stream assertions passed')
if __name__=='__main__':main(sys.argv[1])
