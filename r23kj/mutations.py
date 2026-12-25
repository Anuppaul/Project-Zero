"""External end-to-end signed-input mutation checks, no active state changes."""
import csv,pathlib,random,shutil,sys,tempfile
from test import PACK,K,J,M,invoke,recover,refused,marker,status
R=pathlib.Path(__file__).resolve().parent
def main(out,seed):
 rows=[];rng=random.Random(seed)
 with tempfile.TemporaryDirectory() as d:
  p=pathlib.Path(d);(p/'sentinel').write_bytes(b'keep');before=K.tree(p)
  def case(label,b):
   assert not K.K.check(b),label
   refused(invoke(p,data=b));marker(p);assert not (p/J/'.pz-kj-staged').exists()
   assert not (p/'.pz-active').exists() and not list(p.glob('.pz-stage-*'))
   r=recover(p);assert r.returncode==0 and r.stdout==b'RECOVERED UNIDENTIFIED {"current":null,"generation":0,"previous":null}\n',r
   for pattern in ('.pz-kj-recovered-*','.pz-ki-quarantine-*'):
    result=list(p.glob(pattern));assert len(result)==1;shutil.rmtree(result[0])
   assert K.tree(p)==before;rows.append((label,'refuse + recover'))
  for i in range(256):
   for bit in range(8):case(f'envelope {i}/{bit}',PACK[:i]+bytes([PACK[i]^(1<<bit)])+PACK[i+1:])
  for i in range(300):
   at=rng.randrange(256,len(PACK));bit=rng.randrange(8);case(f'payload {at}/{bit}',PACK[:at]+bytes([PACK[at]^(1<<bit)])+PACK[at+1:])
  for i in range(20):
   b=bytearray(PACK)
   for _ in range(4):b[rng.randrange(len(b))]^=1<<rng.randrange(8)
   case('multi '+str(i),bytes(b))
 with out.open('w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','result'));w.writerows(rows)
 print(len(rows),'signed mutation/refusal/recovery cases passed')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
