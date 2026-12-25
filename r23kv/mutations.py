"""External signed-input mutation and explicit-recovery differential cases."""
import csv,pathlib,random,shutil,sys,tempfile
from test import PACK,K,WORK,invoke,refused,quarantine,tree
R=pathlib.Path(__file__).resolve().parent
def main(out,seed):
 rows=[];rng=random.Random(seed)
 with tempfile.TemporaryDirectory() as d:
  parent=pathlib.Path(d);(parent/'sentinel').write_bytes(b'keep');before=tree(parent)
  def case(label,b):
   assert not K.check(b),label;refused(invoke(parent,data=b))
   assert set(x.name for x in (parent/WORK).iterdir())=={'.pz-ki-owner'}
   q=quarantine(parent);shutil.rmtree(q);assert tree(parent)==before;rows.append((label,'refuse + recover'))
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
