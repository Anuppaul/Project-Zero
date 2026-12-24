"""External fixture and differential tests, no executable instruction generation."""
import csv,fcntl,json,os,random,runpy,signal,stat,subprocess as sp,sys,tempfile,time
from pathlib import Path
R=Path(__file__).resolve().parent
T=runpy.run_path(str(R.parent/'r23jc-abs/test.py'))
A,stage=T['A'],T['stage']
MAX=(1<<63)-1
def expected(g,c,p):return A.encode(dict(generation=g,current=c,previous=p))
def cmd(root,g,c,exe='activate-native'):return [R/exe,root,'activate',str(g),c]
def run(root,g,c,head=None,**kw):
    return sp.run((head or [R/'activate-native'])+[root,'activate',str(g),c],capture_output=True,timeout=15,**kw)
def main(path):
    rows=[]
    def ok(case,cond,detail=''):
        assert cond,(case,detail)
        rows.append((case,detail if isinstance(detail,(int,float)) else 'pass'))
    with tempfile.TemporaryDirectory() as d:
        t=Path(d);root=t/'root';root.mkdir(mode=0o700)
        a,b,c=[stage(root).name for _ in range(3)]
        ptr=root/A.STATE;pending=root/A.PENDING
        base=[sys.executable,R.parent/'r23g/activate.py']
        def put(v):
            ptr.unlink(missing_ok=True)
            if v is not None:ptr.write_bytes(v);ptr.chmod(0o600)
        def raw():return ptr.read_bytes() if ptr.exists() else None
        def compare(case,prior,g,cand,want=None):
            for impl,h in [('G',base),('KA',None)]:
                put(prior)
                p=run(root,g,cand,h)
                if want is None:
                    ok(case+'/'+impl,p.returncode==1 and not p.stdout and raw()==prior,(p.returncode,p.stderr))
                else:
                    ok(case+'/'+impl,p.returncode==0 and p.stdout==want and not p.stderr and raw()==want and not pending.exists(),(p.returncode,p.stdout,p.stderr))
        compare('first',None,0,a,expected(1,a,None))
        compare('replacement',expected(1,a,None),1,b,expected(2,b,a))
        compare('third',expected(2,b,a),2,c,expected(3,c,b))
        for g in [9,99,999,10**18,MAX-1]:
            compare('decimal-carry',expected(g,a,c),g,b,expected(g+1,b,a))
        for g in [0,2,MAX]:
            compare('generation conflict',expected(1,a,None),g,b)
        compare('exhausted',expected(MAX,a,c),MAX,b)
        compare('same current',expected(1,a,None),1,a)
        compare('missing candidate',None,0,'.pz-stage-'+'0'*32)
        compare('missing state positive',None,1,b)
        prior=expected(2,a,c)
        variants=[b'',b'{}',prior+b'\n',prior[:-1],prior.replace(b':2',b':02'),prior.replace(b':2',b':2.0'),prior.replace(b':2',b':true'),prior.replace(b':2',b':-2'),prior.replace(b':2',b':9223372036854775808'),expected(1,a,c),expected(2,a,a),expected(0,a,None),prior.replace(a.encode(),b'X'*42),prior.replace(c.encode(),b'X'*42),prior.replace(b'"current":',b'"current": '),b'x'*513]
        variants += [prior[:k] for k in range(len(prior))]
        rng=random.Random(2301)
        for _ in range(96):
            v=bytearray(prior);i=rng.randrange(len(v));v[i]^=1<<rng.randrange(8);variants.append(bytes(v))
        for i,v in enumerate(variants):
            want=None
            try:
                decoded=A.decode(v)
                if decoded['generation']==2 and decoded['current']==a:want=expected(3,b,a)
            except (ValueError,UnicodeError,A.S.Refusal):pass
            compare('state-mutation-'+str(i),v,2,b,want)
        put(expected(1,a,None))
        for val in ['00','+1',' 1','1_0','-1','9223372036854775808','1x','']:
            p=run(root,val,b);ok('strict CLI',p.returncode==1 and raw()==expected(1,a,None),(val,p.stderr))
        for name in ('',a.upper(),a+'x','../'+a,a[:-1]):
            p=run(root,1,name);ok('invalid candidate',p.returncode==1 and raw()==expected(1,a,None),name)
        # All candidate and current integrity checks, exact namespace and contents.
        for name in (a,b):
            for rel in ('tools/verify-profile','tools/launch-static','profile/lib/network-sdk-v1.0.bin'):
                f=root/name/rel;before=f.read_bytes();mode=stat.S_IMODE(f.stat().st_mode)
                f.write_bytes(bytes([before[0]^1])+before[1:])
                compare('corrupt '+rel,expected(1,a,None),1,b)
                f.write_bytes(before);f.chmod(mode)
            for rel in ('','tools','profile'):
                f=root/name/rel/'extra';f.write_bytes(b'!')
                compare('extra entry '+rel,expected(1,a,None),1,b);f.unlink()
            for rel in ('','tools','tools/verify-profile'):
                f=root/name/rel;mode=stat.S_IMODE(f.stat().st_mode);f.chmod(0o777)
                compare('wrong mode '+rel,expected(1,a,None),1,b);f.chmod(mode)
        # Suspicious pending modes/inodes retained; ordinary interrupted scratch removed.
        for mode in (0,0o200,0o400,0o600,0o644,0o700):
            for h in (base,None):
                put(expected(1,a,None));pending.write_bytes(b'old');pending.chmod(mode)
                p=run(root,1,b,h);valid=(mode&~0o600)==0
                ok('pending mode',((p.returncode==0 and raw()==expected(2,b,a) and not pending.exists()) if valid else (p.returncode==1 and raw()==expected(1,a,None) and pending.exists())),(mode,p.stderr))
                pending.unlink(missing_ok=True)
        sentinel=t/'sentinel';sentinel.write_bytes(b'sentinel')
        for kind in ('symlink','hardlink','fifo','dir','oversize'):
            for h in (base,None):
                put(expected(1,a,None))
                if kind=='symlink':pending.symlink_to(sentinel)
                elif kind=='hardlink':os.link(sentinel,pending)
                elif kind=='fifo':os.mkfifo(pending,0o600)
                elif kind=='dir':pending.mkdir(mode=0o700)
                else:pending.write_bytes(b'x'*513);pending.chmod(0o600)
                p=run(root,1,b,h);ok('unsafe pending '+kind,p.returncode==1 and raw()==expected(1,a,None) and pending.lstat() and sentinel.read_bytes()==b'sentinel',p.stderr)
                if kind=='dir':pending.rmdir()
                else:pending.unlink()
        for mode in (0o644,0o400,0o700):
            put(expected(1,a,None));ptr.chmod(mode);p=run(root,1,b);ok('unsafe state mode',p.returncode==1 and raw()==expected(1,a,None),p.stderr)
        for kind in ('symlink','hardlink','fifo','dir'):
            ptr.unlink(missing_ok=True)
            sentinel.chmod(0o600)
            if kind=='symlink':ptr.symlink_to(sentinel)
            elif kind=='hardlink':os.link(sentinel,ptr)
            elif kind=='fifo':os.mkfifo(ptr,0o600)
            else:ptr.mkdir(mode=0o700)
            inode=ptr.lstat()
            q=run(root,0,b)
            ok('unsafe state '+kind,q.returncode==1 and ptr.lstat().st_ino==inode.st_ino and sentinel.read_bytes()==b'sentinel')
            if kind=='dir':ptr.rmdir()
            else:ptr.unlink()
        put(expected(1,a,None))
        saved=root/'saved-stage'
        (root/b).rename(saved);(root/b).symlink_to(saved,target_is_directory=True)
        q=run(root,1,b);ok('symlink candidate',q.returncode==1 and raw()==expected(1,a,None))
        (root/b).unlink();saved.rename(root/b)
        alias=t/'alias';alias.symlink_to(root,target_is_directory=True)
        q=run(alias,1,b);ok('symlink parent',q.returncode==1 and raw()==expected(1,a,None))
        root.chmod(0o755);q=run(root,1,b);ok('unsafe parent mode',q.returncode==1 and raw()==expected(1,a,None));root.chmod(0o700)
        # Safe pending residue must not be removed on pre-publication refusal.
        pending.write_bytes(b'residue');pending.chmod(0o600)
        q=run(root,0,b);ok('refusal preserves pending',q.returncode==1 and pending.read_bytes()==b'residue' and raw()==expected(1,a,None));pending.unlink()
        # Real SIGKILL at each literal native checkpoint, with absent or existing state.
        for prior,g,cand,nextval in [(None,0,a,expected(1,a,None)),(expected(1,a,None),1,b,expected(2,b,a))]:
            for phase in ('created','written','file-synced','renamed','directory-synced'):
                put(prior)
                p=sp.Popen(cmd(root,g,cand,'probe-'+phase),stdout=sp.PIPE,stderr=sp.PIPE,umask=0o777)
                pid,status=os.waitpid(p.pid,os.WUNTRACED)
                ok('checkpoint '+phase,os.WIFSTOPPED(status) and os.WSTOPSIG(status)==signal.SIGSTOP)
                p.kill();out,err=p.communicate(timeout=4)
                chosen=nextval if phase in ('renamed','directory-synced') else prior
                ok('kill boundary '+phase,p.returncode==-9 and not out and not err and raw()==chosen, (p.returncode,raw()))
                ok('pending boundary '+phase,pending.exists()==(phase in ('created','written','file-synced')))
                result=A.operate(root,'recover')
                ok('external recovery',A.encode(result)==(chosen or A.encode(A.EMPTY)) and not pending.exists())
        # Real competing writers (same expected generation): exactly one succeeds.
        for i in range(12):
            put(expected(1,a,None))
            ps=[sp.Popen(cmd(root,1,n),stdout=sp.PIPE,stderr=sp.PIPE) for n in (b,c)]
            results=[p.communicate(timeout=15) for p in ps]
            ok('CAS winner',sorted(p.returncode for p in ps)==[0,1] and raw() in (expected(2,b,a),expected(2,c,a)) and not pending.exists())
            ok('CAS ack',sum(out==raw() for out,err in results)==1)
        # Consumer shares lock: hold writer at renamed, then launch waits for release.
        data=t/'data';data.mkdir(mode=0o700)
        put(expected(1,a,None))
        p=sp.Popen(cmd(root,1,b,'probe-renamed'),stdout=sp.PIPE,stderr=sp.PIPE)
        os.waitpid(p.pid,os.WUNTRACED)
        q=sp.Popen([R.parent/'r23jc-abs/launch-active',root,'2',b,'store-check',data],stdout=sp.PIPE,stderr=sp.PIPE)
        time.sleep(.12);ok('consumer blocked behind exclusive writer',q.poll() is None)
        p.send_signal(signal.SIGCONT);out,err=p.communicate(timeout=5);qo,qe=q.communicate(timeout=5)
        ok('writer ack',p.returncode==0 and out==expected(2,b,a) and not err)
        ok('unchanged consumer',q.returncode==4 and not qo and not qe,(q.returncode,qo,qe))
        ok('external rollback',A.operate(root,'rollback',2)==dict(generation=3,current=a,previous=None))
        # Post-commit acknowledgement failure.
        put(expected(1,a,None))
        with open('/dev/full','wb') as f:
            p=sp.run(cmd(root,1,b),stdout=f,stderr=sp.PIPE,timeout=15)
        ok('ack uncertain',p.returncode==1 and raw()==expected(2,b,a) and b'acknowledgement uncertain' in p.stderr,p.stderr)
        # Lock admission: native should wait, then re-read state after release.
        put(expected(1,a,None));fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        fcntl.flock(fd,fcntl.LOCK_EX);p=sp.Popen(cmd(root,1,b),stdout=sp.PIPE,stderr=sp.PIPE)
        time.sleep(.12);ok('admission waits',p.poll() is None);put(expected(2,c,a));os.close(fd)
        out,err=p.communicate(timeout=5);ok('stale after admission',p.returncode==1 and not out and raw()==expected(2,c,a),err)
        # Real budget with held lock; no shortened clocks.
        fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
        start=time.monotonic()
        try:q=run(root,2,b)
        finally:os.close(fd)
        elapsed=time.monotonic()-start
        ok('bounded admission',q.returncode==1 and not q.stdout and b'lock.timeout' in q.stderr and 9.8<=elapsed<14 and raw()==expected(2,c,a),elapsed)
    with path.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['assertion','detail']);w.writerows(rows)
    print(len(rows),'assertions passed')
if __name__=='__main__':main(Path(sys.argv[1]))
