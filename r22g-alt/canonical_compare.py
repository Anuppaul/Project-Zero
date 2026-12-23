"""Matched direct comparison of the alternative with published canonical R22-G."""
import csv,hashlib,os,pathlib,random,statistics,sys,concurrent.futures,time
from bench import transaction
from test import R,MAX,receipt
def main():
 out=pathlib.Path(sys.argv[1]);canonical=R.parent/'r22g'/'client'
 assert hashlib.sha256(canonical.read_bytes()).hexdigest()=='3e28bf283b0563a7b32ca3fc17e8612f03ba4c085d8f6fd1150d7768af66385c'
 # transaction() looks up any non-native, non-process identifier in cd.
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(2208);ds={s:rng.randbytes(s) for s in (0,65536,MAX)};acks={s:receipt(d) for s,d in ds.items()}
 rows=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  for f in [pool.submit(time.sleep,.01) for _ in range(16)]:f.result()
  for r in (1,2):
   for n,s,mode in ((1,0,'startup'),(16,65536,'time'),(16,MAX,'time')):
    for g in range(16):
     for build in (('native','client') if (g+r)%2 else ('client','native')):
      v=transaction(build,n,ds[s],acks[s],canonical.parent,pool,mode)
      rows.append((r,n,s,mode,g,'alternate' if build=='native' else 'canonical',v if mode=='startup' else v[0],'' if mode=='startup' else v[1]))
 with open(out/'canonical-compare.csv','w') as f:
  w=csv.writer(f);w.writerow(('repeat','sessions','bytes_per_session','mode','group','build','wall_or_first_header_ns','client_cpu_ns'));w.writerows(rows)
 with open(out/'canonical-summary.csv','w') as f:
  w=csv.writer(f);w.writerow(('repeat','sessions','bytes_per_session','mode','build','median_wall_or_first_header_ns','median_client_cpu_ns','groups'))
  for r in (1,2):
   for n,s,mode in ((1,0,'startup'),(16,65536,'time'),(16,MAX,'time')):
    for b in ('alternate','canonical'):
     vs=[x for x in rows if x[:4]==(r,n,s,mode) and x[5]==b];assert len(vs)==16
     w.writerow((r,n,s,mode,b,statistics.median(x[6] for x in vs),'' if mode=='startup' else statistics.median(x[7] for x in vs),len(vs)))
if __name__=='__main__':main()
