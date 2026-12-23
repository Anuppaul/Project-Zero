"""External active-stage integration, independent native protocol fixtures."""
import csv,errno,fcntl,hashlib,json,os,resource,signal,statistics,struct,subprocess as sp,sys,tempfile,time
from pathlib import Path
from unittest.mock import patch
import launch as H
A=H.A;S=H.S
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r23d'))
from oracle import packet
sys.path.insert(0,str(R.parent/'r21c'))
from test import rec,image,query,LATEST
P=packet()
CAT=json.loads(P[256:10372])
DIGESTS={e['path']:e['sha256'] for e in CAT['entries']}
COUNTS={}
def ok(label,cond):
    assert cond,label
    COUNTS[label]=COUNTS.get(label,0)+1
def stage(root):
    with tempfile.TemporaryFile() as f:
        f.write(P);f.seek(0);return S.stage(f.fileno(),root)
def cmd(root,g,name,selector,*args):
    return [sys.executable,R/'launch.py',root,str(g),name,selector,*map(str,args)]
def run(root,g,name,selector,*args,data=b''):
    p=sp.run(cmd(root,g,name,selector,*args),input=data,capture_output=True,timeout=15)
    return p.returncode,p.stdout,p.stderr
def raw(root):
    p=root/A.STATE
    return p.read_bytes() if p.exists() else None
def deny(root,label,fn):
    before=raw(root)
    try:fn()
    except (S.Refusal,OSError,ValueError,RecursionError,sp.SubprocessError):
        ok(label,raw(root)==before)
    else:raise AssertionError(label+' accepted')
def fnv(data):
    v=14695981039346656037
    for c in data:v=((v^c)*1099511628211)&((1<<64)-1)
    return v
def frame(data):return struct.pack('<Q',len(data))+data
def reply(data):return struct.pack('<QQ',len(data),fnv(data))+data
def target_pid(parent):
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        if parent.poll() is not None:raise AssertionError('coordinator exited before target observation')
        for proc in Path('/proc').iterdir():
            if not proc.name.isdecimal():continue
            try:
                status=(proc/'status').read_text()
                if f'PPid:\t{parent.pid}\n' in status and 'memfd:pz-verified' in os.readlink(proc/'exe'):
                    return int(proc.name)
            except (FileNotFoundError,ProcessLookupError,PermissionError):pass
        time.sleep(.002)
    raise AssertionError('native sealed target not observed')
def run_suite():
    with tempfile.TemporaryDirectory() as td:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700)
        a,b=stage(root),stage(root);x,y=a.name,b.name
        data=t/'data';data.mkdir(mode=0o700)
        (root/'keep').write_bytes(b'sentinel')
        def op(*args):return A.operate(root,*args)
        def launch(g,n,sel,*args,inp=b''):
            return H.launch(root,g,n,sel,list(map(str,args)),input=inp,capture_output=True)
        def ret(g,n,sel,*args,inp=b''):
            p=launch(g,n,sel,*args,inp=inp);return p.returncode,p.stdout,p.stderr
        deny(root,'no active state',lambda:launch(0,x,'store-check',data))
        op('activate',0,x)
        pending=root/A.PENDING;pending.write_bytes(b'ignored');pending.chmod(0o600)
        def storage(app,inp=b'',status=0,expected=b''):
            ok('native storage exact status/output',run(root,1,x,'store-'+app,data,data=inp)==(status,expected,b''))
        for app in ('check','recover','snapshot'):storage(app,status=4)
        storage('get',query(LATEST,1),4)
        r1=rec(1,{1:b'one',2:b'two',3:b''});r2=rec(2,{1:b'new',2:None,4:bytes(range(240))})
        for i,r in enumerate((r1,r2),1):
            storage('commit',r);storage('check');storage('snapshot',expected=image([r1,r2][:i]))
            ok('persistent journal byte identity',(data/'versions.pzt').read_bytes()==image([r1,r2][:i]))
        for g,k,v in ((1,1,b'one'),(1,2,b'two'),(1,3,b''),(2,1,b'new'),(LATEST,4,bytes(range(240)))):
            storage('get',query(g,k),expected=v)
        for g,k in ((2,2),(3,1),(LATEST,99)):storage('get',query(g,k),4)
        storage('get',b'x',1);storage('commit',r2,5)
        (data/'.pz-txn-pending').write_bytes(b'torn')
        storage('recover')
        ok('target pending removed',(data/'.pz-txn-pending').exists()==False)
        for v in ('1.0','1.1'):
            for mode in ((),('a',),('b',),('f',)):
                for payload in (b'',b'payload',bytes(range(256))*16):
                    ok('native local exchange exact status/output',run(root,1,x,'local-exchange',v,*mode,data=frame(payload))==(0,reply(payload),b''))
        p=run(root,1,x,'local-exchange','1.0',data=b'x')
        ok('native invalid input propagated',p[0] not in (0,124,125,126) and not p[1])
        ok('consumer preserves manager pending',pending.read_bytes()==b'ignored')
        for gen,name in ((0,x),(2,x),(1,y),(1,'../'+x),(True,x)):
            deny(root,'identity conflict',lambda:launch(gen,name,'store-check',data))
        for sel,args in (('unknown',[data]),('../store-check',[data]),('store-check',['relative']),
                          ('store-check',[a]),('store-check',[root]),('store-check',[t]),
                          ('store-check',[data,'extra']),('local-exchange',['1.2']),
                          ('local-exchange',['1.0','unknown']),('local-exchange',['/tmp/package'])):
            deny(root,'selector/path denied',lambda:launch(1,x,sel,*args))
        active=root/A.STATE;good=active.read_bytes()
        for invalid in (b'',b'{}',good+b'\n',A.encode({'generation':1,'current':x,'previous':x}),b' '*513):
            active.write_bytes(invalid)
            try:deny(root,'bad committed pointer',lambda:launch(1,x,'store-check',data))
            finally:active.write_bytes(good)
        for f in sorted(a.rglob('*')):
            if not f.is_file():continue
            orig=f.read_bytes();f.write_bytes(bytes([orig[0]^1])+orig[1:] if orig else b'X')
            try:deny(root,'all stage file mutations denied',lambda:launch(1,x,'store-check',data))
            finally:f.write_bytes(orig)
        for f in (a,a/'tools',a/'profile',a/'tools/launch-static',a/'profile/bin/store-check'):
            mode=f.stat().st_mode&0o777;f.chmod(0o777)
            try:deny(root,'mode mismatch',lambda:launch(1,x,'store-check',data))
            finally:f.chmod(mode)
        for d in (a,a/'profile',a/'tools'):
            f=d/'extra';f.write_bytes(b'x')
            try:deny(root,'extra stage entry',lambda:launch(1,x,'store-check',data))
            finally:f.unlink()
        f=a/'tools/launch-static';hold=f.with_name('original')
        f.rename(hold);f.symlink_to(hold)
        try:deny(root,'symlink launcher',lambda:launch(1,x,'store-check',data))
        finally:f.unlink();hold.rename(f)
        link=t/'hardlink';os.link(f,link)
        try:deny(root,'hardlinked launcher',lambda:launch(1,x,'store-check',data))
        finally:link.unlink()
        # The stage FD and launcher memfd can be inspected before native exec.
        original=f.read_bytes()
        def replace_source(stagefd,fd):
            ok('pinned stage directory inode',os.fstat(stagefd).st_ino==a.stat().st_ino)
            ok('launcher six seals',fcntl.fcntl(fd,1034)==63 and os.fstat(fd).st_mode&0o7777==0o500)
            ok('launcher sealed exact digest',hashlib.sha256(os.pread(fd,len(original)+1,0)).hexdigest()==S.PINS[3][1])
            try:os.pwrite(fd,b'X',0)
            except OSError as e:ok('launcher sealed write denied',e.errno==errno.EPERM)
            else:raise AssertionError('sealed launcher writable')
            f.write_bytes(b'X'*len(original))
        try:
            with patch.object(H,'checkpoint',replace_source):
                ok('source launcher overwrite after seal retained execution',ret(1,x,'store-check',data)==(0,b'',b''))
        finally:f.write_bytes(original)
        target=a/'profile/bin/store-check';original=target.read_bytes()
        try:
            with patch.object(H,'checkpoint',lambda stagefd,fd:target.write_bytes(b'X'*len(original))):
                ok('post-profile-check target corruption refused natively',ret(1,x,'store-check',data)==(125,b'',b''))
        finally:target.write_bytes(original)
        before_fds=len(os.listdir('/proc/self/fd'))
        with patch.object(H.os,'memfd_create',side_effect=OSError(errno.ENOSPC,'injected')):
            deny(root,'snapshot creation failure',lambda:launch(1,x,'store-check',data))
        read,write=os.pipe()
        try:
            with patch.object(H,'TIMEOUT',0.15):
                before=raw(root)
                try:H.launch(root,1,x,'store-commit',[str(data)],stdin=read,capture_output=True)
                except sp.TimeoutExpired:ok('actual target timeout',raw(root)==before)
                else:raise AssertionError('timeout not reached')
        finally:os.close(read);os.close(write)
        ok('failure path FD cleanup',len(os.listdir('/proc/self/fd'))==before_fds)
        # Both writer operations wait while the *actual* sealed target blocks on stdin.
        def observe(gen,name,selected,compete=False):
            d=t/f'live-{gen}';d.mkdir(mode=0o700)
            extra=os.open('/dev/null',os.O_RDONLY)
            p=sp.Popen(cmd(root,gen,name,'store-commit',d),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,
                       pass_fds=(extra,),env={**os.environ,'PZ_DUMMY':'not-a-secret'})
            writers=[]
            try:
                pid=target_pid(p)
                ok('actual native target selected cwd',Path(os.readlink(f'/proc/{pid}/cwd'))==selected)
                ok('actual target sealed executable exact digest',hashlib.sha256(Path(f'/proc/{pid}/exe').read_bytes()).hexdigest()==DIGESTS['bin/store-commit'])
                ok('actual target empty environment',Path(f'/proc/{pid}/environ').read_bytes()==b'')
                ok('actual target no-new-privs','NoNewPrivs:\t1' in Path(f'/proc/{pid}/status').read_text())
                ok('extra descriptor closed by target',not Path(f'/proc/{pid}/fd/{extra}').exists() or os.readlink(f'/proc/{pid}/fd/{extra}')!='/dev/null')
                if compete:
                    for _ in range(2):
                        writers.append(sp.Popen([sys.executable,R.parent/'r23g/activate.py',root,'activate',str(gen),y],
                                                 stdout=sp.PIPE,stderr=sp.PIPE))
                    # Independently prove lock is held, not just process startup delay.
                    _,fd=S.parent_fd(root)
                    try:
                        try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                        except BlockingIOError:ok('exclusive manager lock denied while live',True)
                        else:raise AssertionError('reader lock absent')
                    finally:os.close(fd)
                    time.sleep(.15)
                    ok('competing writers remain blocked',all(w.poll() is None for w in writers))
                    ok('pointer unchanged while target alive',raw(root)==good)
                out,err=p.communicate(r1,timeout=5)
                ok('native target completion',(p.returncode,out,err)==(0,b'',b''))
                ok('live target persistent journal',(d/'versions.pzt').read_bytes()==image([r1]))
                if compete:
                    outs=[w.communicate(timeout=5) for w in writers]
                    ok('one writer commits after reader exits',sorted(w.returncode for w in writers)==[0,1])
                    ok('writer exact acknowledgement',sum(o[0]==A.encode({'generation':2,'current':y,'previous':x}) and not o[1] for o in outs)==1)
            finally:
                os.close(extra)
                for proc in [p,*writers]:
                    if proc.poll() is None:proc.kill();proc.wait()
        observe(1,x,a,True)
        ok('active update selected',op('status')=={'generation':2,'current':y,'previous':x})
        deny(root,'stale launch after update',lambda:launch(1,x,'store-check',data))
        observe(2,y,b)
        ok('rollback selected original',op('rollback',2)=={'generation':3,'current':x,'previous':None})
        deny(root,'stale launch after rollback',lambda:launch(2,y,'store-check',data))
        observe(3,x,a)
        ok('manager state exact after all launches',op('status')=={'generation':3,'current':x,'previous':None})
        ok('both stage trees and unrelated sentinel preserved',set(p.name for p in root.iterdir())=={x,y,A.STATE,'keep'} and (root/'keep').read_bytes()==b'sentinel')
    for k,v in COUNTS.items():print(k,v)
    print('TOTAL',sum(COUNTS.values()),'active-launch assertions')

def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def bench():
    with tempfile.TemporaryDirectory() as td,(R/'run/benchmark.csv').open('w',newline='') as f:
        t=Path(td);root=t/'parent';root.mkdir(mode=0o700);a=stage(root)
        A.operate(root,'activate',0,a.name)
        d=t/'data';d.mkdir(mode=0o700);(d/'versions.pzt').write_bytes(image([rec(1,{1:b'one'})]));(d/'versions.pzt').chmod(0o600)
        commands={'C':[R.parent/'r23c/launch-static',a/'profile','store-check',d],'H':cmd(root,1,a.name,'store-check',d)}
        w=csv.writer(f);w.writerow(('repeat','pair','order','C_wall_ms','H_wall_ms','C_cpu_ms','H_cpu_ms'))
        for rep in range(2):
            rows=[]
            for i in range(30):
                order=('C','H') if i%2==0 else ('H','C');vals={}
                for k in order:
                    c=cpu();start=time.perf_counter_ns()
                    p=sp.run(commands[k],input=b'',capture_output=True,timeout=15,env={})
                    vals[k]=((time.perf_counter_ns()-start)/1e6,cpu()-c)
                    assert (p.returncode,p.stdout,p.stderr)==(0,b'',b'')
                row=tuple(vals[k][j] for j in range(2) for k in ('C','H'));rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
            print('repeat',rep+1,'C/H wall then CPU medians ms',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run_suite()
