"""Optional external report rendering / exact raw guard extraction."""
import argparse,json,struct,sys
from catalog import MAGIC,NAMES
STATES=('ABSENT','EXACT','UNVERIFIED','UNSAFE')
def decode(b):
 if len(b)!=168 or b[:8]!=MAGIC:raise ValueError('report length or magic')
 rows=[]
 for i,n in enumerate(NAMES):
  status,res,dev,ino,mode,uid=struct.unpack_from('<IIQQII',b,8+32*i)
  if status>=len(STATES) or res or (not status and any((dev,ino,mode,uid))) or (status in (1,2) and mode!=0o40700):raise ValueError('invalid record')
  rows.append(dict(name=n,state=STATES[status],dev=dev,ino=ino,mode=oct(mode),uid=uid,guard=b[16+32*i:32+32*i].hex() if status in (1,2) else None))
 return rows
def main():
 p=argparse.ArgumentParser();p.add_argument('report');p.add_argument('--token',type=int,choices=range(5));a=p.parse_args()
 with open(a.report,'rb') as f:b=f.read(169)
 try:
  rows=decode(b)
  if a.token is None:print(json.dumps(rows,indent=2))
  else:
   guard=rows[a.token]['guard']
   if guard is None:raise ValueError('no eligible root identity')
   sys.stdout.buffer.write(bytes.fromhex(guard))
 except ValueError as e:p.exit(1,str(e)+'\n')
if __name__=='__main__':main()
