"""Independent recovery plan policy and exact token oracle."""
if not __debug__:raise RuntimeError('Assertions required')
import os,sys,tempfile,stat,subprocess as sp,importlib.util,json,signal,resource,hashlib,struct,fcntl
from pathlib import Path
R=Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('lease_oracle',ROOT/'r28an/test.py')
AN=importlib.util.module_from_spec(spec);spec.loader.exec_module(AN)
AM,AL,AK,AJ,AI,H,P=AN.AM,AN.AL,AN.AK,AN.AJ,AN.AI,AN.H,AN.P
def metadata(path):
 try:s=path.lstat()
 except FileNotFoundError:return bytes(80)
 mt,mn=divmod(s.st_mtime_ns,10**9);ct,cn=divmod(s.st_ctime_ns,10**9)
 return struct.pack('<IQQQIIIQqqqq',1,s.st_dev,s.st_ino,s.st_nlink,s.st_mode,s.st_uid,s.st_gid,s.st_size,mt,mn,ct,cn)
def token(d,a,name):
 ds,as_=d.stat(),a.stat();n=name.encode()
 journal=(a/name).read_bytes();assert len(journal)==232
 material=struct.pack('<8sQQQQII64s',b'PZWPLAN1',ds.st_dev,ds.st_ino,as_.st_dev,as_.st_ino,len(n),0,n)+journal+metadata(d/name)+metadata(a/name)
 assert len(material)==504
 return hashlib.sha256(material).hexdigest()
def disposition(j,b,p):
 if (j,b,p)==(1,1,1):return 'retry-resync'
 if (j,b,p)==(1,1,2):return 'preserve-mismatch'
 if 2 in (j,b):return 'preserve-invalid'
 if (j,b,p)==(1,0,0):return 'preserve-journal'
 if (j,b,p)==(0,1,0):return 'require-authority'
 if (j,b,p)==(0,0,0):return 'hold-absent'
 raise AssertionError((j,b,p))
def expected(d,a,entries):
 out=[]
 for n,(j,b,p) in sorted(entries.items()):
  action=disposition(j,b,p);out.append(dict(name=n,journal=j,bundle=b,pair=p,action=action,token=token(d,a,n) if action=='retry-resync' else None))
 return json.dumps({'snapshot':'leased-observed-stable','policy':'PZWPLAN1','entries':out},separators=(',',':')).encode()+b'\n'
def run(exe,bfd,afd,d,a,entries=None,code=0,**kw):
 p,s=AK.spawn(exe,[],bfd,afd,**kw)
 try:
  out,err=p.communicate(timeout=45);assert p.returncode==code and not err,(p.returncode,code,out[:500],err)
  want=expected(d,a,entries) if code==0 else b''
  assert out==want,(out[:500],want[:500]);assert s.recv(1)==b'';return out
 finally:P.cleanup(p,s)
def main(exe,report):
 H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));out=[]
 def ok(n):out.append(n);print(n,flush=True)
 pub=ROOT/'r28an/fixtures/leased-publisher.elf';rec=ROOT/'r28an/fixtures/leased-recover.elf';inv=ROOT/'r28an/fixtures/leased-inventory.elf'
 with tempfile.TemporaryDirectory() as t:
  d,a,bfd,afd=AK.dirs(t);p=s=None
  try:
   run(exe,bfd,afd,d,a,{});ok('empty plan exact policy')
   entries={};b=H.expected([(1,0,0)],'summary')
   for j in (0,1,2):
    for v in (0,1,2):
     if j==v==0:continue
     n=f'state-{j}{v}'
     if j:AJ.place(a/n,AK.record(d,n,b) if j==1 else b'bad')
     if v:AJ.place(d/n,b if v==1 else b'bad')
     entries[n]=(j,v,int(j==v==1))
   n='mismatch';AJ.place(a/n,AK.record(d,n,b));AJ.place(d/n,H.expected([(9,0,0)],'summary'));entries[n]=(1,1,2)
   (d/'symlink').symlink_to('absent');entries['symlink']=(0,2,0)
   os.mkfifo(a/'fifo',0o600);entries['fifo']=(2,0,0)
   initial=run(exe,bfd,afd,d,a,entries);assert initial==run(exe,bfd,afd,d,a,entries)
   ok('complete present-state matrix, mismatch, symlink/FIFO and independent tokens')
   for mode in ('summary','profile'):
    for kind,rows in [('empty',[]),('max',[(123456,234567,345678)]*3120)]:
     n=mode+'-'+kind;raw=H.expected(rows,mode);AJ.place(d/n,raw);AJ.place(a/n,AK.record(d,n,raw));entries[n]=(1,1,1)
   run(exe,bfd,afd,d,a,entries);ok('both selectors empty and 3120 rows exact independent intent')
   n='state-11';q=d/n;r=a/n;old=token(d,a,n);b0=q.read_bytes();r0=r.read_bytes()
   # Replacing a file with the same bytes must change inode/metadata binding.
   q.rename(d/'old');AJ.place(q,b0);(d/'old').unlink();new=token(d,a,n);assert new!=old
   run(exe,bfd,afd,d,a,entries);old=new
   # Valid new pair retaining both enum codes changes exact proof/token.
   b1=H.expected([(9,9,9)],'summary');AJ.place(q,b1);AJ.place(r,AK.record(d,n,b1));assert token(d,a,n)!=old
   run(exe,bfd,afd,d,a,entries);ok('same-byte inode replacement and fresh matched proof invalidate prior token')
   old=token(d,a,n);st=q.stat();os.utime(q,ns=(st.st_atime_ns,st.st_mtime_ns+1_000_000));assert token(d,a,n)!=old
   run(exe,bfd,afd,d,a,entries);ok('metadata-only change invalidates prior token')
   # Proof header valid but digest mismatch: no retry token.
   good=r.read_bytes();AJ.place(r,good[:-1]+bytes([good[-1]^1]));entries[n]=(1,1,2);run(exe,bfd,afd,d,a,entries)
   AJ.place(r,good);entries[n]=(1,1,1);ok('untrusted journal digest mismatch never retry eligible')
   before={str(p):p.lstat() for p in list(d.iterdir())+list(a.iterdir())}
   run(exe,bfd,afd,d,a,entries,preexec=AI.reject(74))
   for name,st in before.items():
    now=Path(name).lstat();assert (st.st_ino,st.st_mode,st.st_size,st.st_mtime_ns,st.st_ctime_ns)==(now.st_ino,now.st_mode,now.st_size,now.st_mtime_ns,now.st_ctime_ns)
   ok('all fsync denied and no target mutations; planning only')
   run(exe,bfd,afd,d,a,code=8,preexec=AI.reject(17,32,233));ok('indeterminate child suppresses entire plan')
   run(exe,bfd,afd,d,a,code=3,preexec=AI.reject(73));AN.probe(d);AN.probe(a);ok('lease syscall failure suppresses plan and releases leases')
   p,s=AN.launch(pub,bfd,afd,'busy');P.D.setup(s)
   run(exe,bfd,afd,d,a,code=12);p.kill();P.finish(p,-signal.SIGKILL);AN.probe(d);AN.probe(a);P.cleanup(p,s);p=s=None
   ok('exclusive publisher blocks plan admission')
   h=AN.Held(exe,[],bfd,afd,1,True)
   try:
    AN.inventory(inv,bfd,afd,entries);run(exe,bfd,afd,d,a,entries);AK.recover(rec,bfd,afd,n,code=12);AN.publisher_status(pub,bfd,afd,12,'busy')
    h.finish(expected(d,a,entries));AN.probe(d);AN.probe(a);ok('shared plan lease persists through final output, permits reader only')
   finally:h.close()
   for pth in list(d.iterdir())+list(a.iterdir()):pth.unlink()
   entries={}
   for i in range(256):
    n=f'{i:03d}'+'x'*61;AJ.place(d/n,b);AJ.place(a/n,AK.record(d,n,b));entries[n]=(1,1,1)
   raw=run(exe,bfd,afd,d,a,entries);assert len(raw)<65536 and len({e['token'] for e in json.loads(raw)['entries']})==256
   AJ.place(d/'overflow',b'bad');run(exe,bfd,afd,d,a,code=2);(d/'overflow').unlink();ok('256 maximal matched intent entries and 257th cap')
   for pth in list(d.iterdir())+list(a.iterdir()):pth.unlink()
   q=d/'bundle';r=a/'bundle';AJ.place(q,b);AJ.place(r,AK.record(d,q.name,b))
   AM.raced(exe,bfd,afd,9,lambda:AJ.place(r,AK.record(d,q.name,H.expected([(9,0,0)],'summary'))));AN.probe(d);AN.probe(a)
   ok('actual same-name journal mutation during third scan suppresses plan')
   run(exe,bfd,bfd,d,a,code=1);run(exe,bfd,None,d,a,code=1);AL.regular_output(exe,[],bfd,afd,Path(t)/'stdout');ok('invalid authorities and regular output refused')
  finally:P.cleanup(p,s);os.close(bfd);os.close(afd)
 report.write_text('\n'.join(out)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
