"""Separate hold-EOF memory observations; no timing claims."""
import pathlib,sys,socket,subprocess as sp,tempfile,concurrent.futures,time,random,csv,statistics,os
from bench import R,header,receipt,record,readall,stop,MAX,write
def observe(build,n,d,ack,pool):
 pairs=[socket.socketpair() for _ in range(n)];p=None
 try:
  with tempfile.TemporaryFile() as out:
   fds=[a.fileno() for a,b in pairs];e=R/'pair-server' if build=='pair' else R.parent/'r22f'/'server'
   p=sp.Popen([e,*map(str,fds)],pass_fds=fds,stdout=out)
   for a,b in pairs:a.close()
   wire=header(len(d))+d
   def peer(i):b=pairs[i][1];b.settimeout(3);b.sendall(wire)
   for f in [pool.submit(peer,i) for i in range(n)]:f.result(timeout=4)
   time.sleep(.03)
   roll=pathlib.Path(f'/proc/{p.pid}/smaps_rollup').read_text()
   vals={x.split(':')[0]:int(x.split()[1]) for x in roll.splitlines() if x.startswith(('Rss:','Pss:'))}
   maps=pathlib.Path(f'/proc/{p.pid}/maps').read_text()
   libs={q[5] for l in maps.splitlines() if len(q:=l.split(maxsplit=5))==6 and q[5].startswith('/') and ('.so' in pathlib.Path(q[5]).name or 'ld-linux' in q[5])}
   for a,b in pairs:b.shutdown(socket.SHUT_WR);assert readall(b)==ack
   assert p.wait(timeout=4)==0;out.seek(0);assert out.read()==b''.join(record(i,d,ack) for i in range(n))
   return vals['Rss'],vals['Pss'],len(libs),sum(os.stat(x).st_size for x in libs)
 finally:
  stop(p)
  for a,b in pairs:a.close();b.close()
def run(out):
 os.sched_setaffinity(0,{min(os.sched_getaffinity(0))});rng=random.Random(2208);rows=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=16) as pool:
  for n in (8,16):
   for size in (0,MAX):
    d=rng.randbytes(size);ack=receipt(d)
    for g in range(5):
     for b in ('frozen','pair'):rows.append((n,size,g,b,*observe(b,n,d,ack,pool)))
 write(out/'memory.csv',('sessions','bytes_per_session','group','build','rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes'),rows)
def summary(out):
 rows=list(csv.DictReader(open(out/'memory.csv')))
 k={(int(x['sessions']),int(x['bytes_per_session']),int(x['group']),x['build']) for x in rows}
 assert len(rows)==len(k) and k=={(n,s,g,b) for n in (8,16) for s in (0,MAX) for g in range(5) for b in ('frozen','pair')}
 print('sessions,bytes_per_session,build,median_rss_kib,median_pss_kib,mapped_shared_files,mapped_shared_bytes,groups')
 for n in (8,16):
  for s in (0,MAX):
   for b in ('frozen','pair'):
    xs=[x for x in rows if (int(x['sessions']),int(x['bytes_per_session']),x['build'])==(n,s,b)]
    print(n,s,b,*[statistics.median(int(x[p]) for x in xs) for p in ('rss_kib','pss_kib','mapped_shared_files','mapped_shared_bytes')],5,sep=',')
if __name__=='__main__':
 if sys.argv[1]=='summary':summary(pathlib.Path(sys.argv[2]))
 else:out=pathlib.Path(sys.argv[1]);run(out);summary(out)
