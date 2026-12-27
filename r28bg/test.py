"""External oracle for full native two-tier recovery workflow."""
if not __debug__:raise RuntimeError('Assertions required')
import importlib.util,os,sys,resource,tempfile,fcntl,contextlib,json,signal,time,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
spec=importlib.util.spec_from_file_location('prior', ROOT/'r28bf/test.py')
BF=importlib.util.module_from_spec(spec);spec.loader.exec_module(BF)
BD,H,P,AI,AJ,AK,AN,AT,AU,AV,AW,BA,BB,BC=BF.BD,BF.H,BF.P,BF.AI,BF.AJ,BF.AK,BF.AN,BF.AT,BF.AU,BF.AV,BF.AW,BF.BA,BF.BB,BF.BC
PIN=ROOT/'r28bf/fixtures/workflow-coordinator.elf'
@contextlib.contextmanager
def borrowed(fds,image):
    # External harness only: preserve any caller fd8 and all directory
    # handles, then give native executable exact documented inherited fd.
    copied=[fcntl.fcntl(f,fcntl.F_DUPFD_CLOEXEC,30) if f is not None else None for f in fds]
    src=fcntl.fcntl(image,fcntl.F_DUPFD_CLOEXEC,30) if image is not None else None
    try:
        flags=fcntl.fcntl(8,fcntl.F_GETFD)
        backup=fcntl.fcntl(8,fcntl.F_DUPFD_CLOEXEC,30)
    except OSError:
        flags=backup=None
    try:
        if src is not None:os.dup2(src,8)
        elif backup is not None:os.close(8)
        yield copied
    finally:
        if backup is not None:
            os.dup2(backup,8);fcntl.fcntl(8,fcntl.F_SETFD,flags);os.close(backup)
        else:
            try:os.close(8)
            except OSError:pass
        for f in [*copied,src]:
            if f is not None:os.close(f)
def run(exe,fds,image,args,**kw):
    with borrowed(fds,image) as ff:
        return BB.observed(exe,args,*ff,**kw)
def gate(exe,fds,image,args,nr,parent_only=False,cls=BF.Gate):
    with borrowed(fds,image) as ff:
        return cls(exe,args,*ff,b'',nr,parent_only)
def output(exe,fds,image,args,code=0,**kw):
    st,out=run(exe,fds,image,args,**kw)
    assert st==code<<8,(st,code,args,out)
    if code not in (0,10):assert out==b'',(code,out)
    return out
def verify(fds,args,events,publications,out,code=0,historical=0,phase=None,final_status=None,resync_phase=None):
    fd,afd,ofd,pfd=fds;n,tok,first,second,_=args
    q=events/first;target=publications/second
    raw=BF.read_exact(q);hist_code=10 if historical else 0;hist_wait=hist_code<<8
    assert raw==AT.AS.expected(fd,afd,n,tok,historical,phase if phase is not None else AT.AQ.FULL if historical==0 else AT.AQ.ZERO)
    checked=json.loads(AV.inspect(ROOT/'r28av/fixtures/envelope-inspect.elf',fd,afd,ofd,n,tok,hist_wait,q,raw,hist_code))
    ctx=[n,tok,str(hist_wait),first,checked['envelope']['envelope_body_sha256'],str(checked['stored_device']),str(checked['stored_inode'])]
    payload=BF.read_exact(target)
    status=final_status if final_status is not None else hist_code
    assert payload==BD.AZ.expected(fd,afd,ofd,ctx,status,resync_phase if resync_phase is not None else BD.AX.FULL if status in (0,10) else BD.AX.ZERO)
    assert out==BD.want(target,payload,code<<8)
    BC.inspect(BD.inspector,fd,afd,ofd,pfd,ctx,code<<8,target,payload,code)
    return ctx
def main(exe,report):
    H.T.B.setup_loopback();resource.setrlimit(resource.RLIMIT_CORE,(0,0));rows=[]
    def ok(s):rows.append(s);print(s,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        t=Path(tmp);d,a,fd,afd=AK.dirs(tmp);events=t/'events';events.mkdir(mode=0o700);ofd=os.open(events,os.O_RDONLY|os.O_DIRECTORY)
        pub=t/'published';pub.mkdir(mode=0o700);pfd=os.open(pub,os.O_RDONLY|os.O_DIRECTORY)
        fds=(fd,afd,ofd,pfd);image=os.open(PIN,os.O_RDONLY|os.O_NOATIME)
        try:
            n='bundle';raw=H.expected([(1,0,0)],'summary');AJ.place(d/n,raw);AJ.place(a/n,AK.record(d,n,raw))
            tok=BD.intent(fd,afd,d,a,n);args=[n,tok,'event','final','10']
            out=output(exe,fds,image,args)
            verify(fds,args,events,pub,out)
            ok('native actual recovery through both evidence tiers and independent exact oracle')
            q,target=events/'event',pub/'final'
            first,second=BF.read_exact(q),BF.read_exact(target)
            def expected_now():
                stat=q.stat();ctx=[n,tok,'0','event',first[-32:].hex(),str(stat.st_dev),str(stat.st_ino)]
                return BD.AZ.expected(fd,afd,ofd,ctx,0,BD.AX.FULL)
            def clear():
                for x in (q,target):
                    if x.exists():x.unlink()
            def invoke(code=0,ar=args,im=image,ff=fds,**kw):
                return output(exe,ff,im,ar,code,**kw)
            def barrier(nr,ar=args,im=image,parent_only=False,cls=BF.Gate):
                return gate(exe,fds,im,ar,nr,parent_only,cls)
            before=[AV.meta(q),AV.meta(target)]
            invoke(6);assert [AV.meta(q),AV.meta(target)]==before
            other=[n,tok,'alternate','final','10'];invoke(8,other)
            assert (events/'alternate').exists() and BF.read_exact(target)==second
            (events/'alternate').unlink();clear()
            ok('both publication names independently refuse replacement, preserving earlier evidence')
            for i,bad in ((0,'../x'),(1,'F'*64),(2,'a/b'),(3,'-x'),(4,'01'),(4,'3601'),(4,'0')):
                ar=list(args);ar[i]=bad;invoke(1,ar)
            for ff in ((fd,afd,ofd,None),(fd,afd,ofd,ofd),(fd,afd,fd,pfd)):
                invoke(1,ff=ff)
            assert not q.exists() and not target.exists()
            ok('canonical arguments and four distinct directory authorities required before child launch')
            invoke(1,im=None,preexec=AI.reject(57,trap=True))
            dirfd=os.open(t,os.O_RDONLY|os.O_DIRECTORY)
            try:invoke(1,im=dirfd,preexec=AI.reject(57,trap=True))
            finally:os.close(dirfd)
            source=PIN.read_bytes()
            for data in (source[:-1],source+b'x',bytes([source[0]^1])+source[1:],source[:len(source)//2]+bytes([source[len(source)//2]^1])+source[len(source)//2+1:],source[:-1]+bytes([source[-1]^1])):
                with tempfile.TemporaryFile() as f:
                    f.write(data);f.flush();ro=os.open(f"/proc/self/fd/{f.fileno()}",os.O_RDONLY)
                    try:invoke(9,im=ro,preexec=AI.reject(57,trap=True))
                    finally:os.close(ro)
            assert not q.exists() and not target.exists()
            ok('missing or unsafe FD8 and exact-size, first/middle/last byte pin tampering refused before recovery')
            os.lseek(image,71,os.SEEK_SET);flags=fcntl.fcntl(image,fcntl.F_GETFL)
            out=invoke();verify(fds,args,events,pub,out)
            assert os.lseek(image,0,os.SEEK_CUR)==71 and fcntl.fcntl(image,fcntl.F_GETFL)==flags;clear()
            ok('explicit image read uses pread, preserves caller offset and flags')
            with tempfile.TemporaryFile() as f:
                f.write(source);f.flush()
                ro=os.open(f"/proc/self/fd/{f.fileno()}",os.O_RDONLY)
                try:h=barrier(322,im=ro)
                finally:os.close(ro)
                try:
                    os.pwrite(f.fileno(),b'BAD!',0);h.resume(h.id);out=BF.drain(h,0)
                    verify(fds,args,events,pub,out)
                finally:h.close();clear()
            ok('actual post-sealing image-source mutation cannot alter executed handoff')
            for nr in (319,293,57,436,228):
                invoke(3,preexec=AI.reject(nr))
            for cmd in (1033,1034):invoke(3,preexec=AI.reject(72,24,cmd))
            assert not q.exists() and not target.exists()
            ok('memfd, seal, pipe, fork, descriptor closure and clock failures suppress workflow')
            for index,code,exists in ((0,5,False),(3,6,False),(4,7,True),(5,8,True)):
                h=barrier(322)
                try:
                    for _ in range(index):h.next()
                    h.fail(code);assert q.exists()==exists and not target.exists()
                    if exists:assert BF.read_exact(q)==first
                finally:h.close();clear()
            ok('actual four outer child exec denials fail closed at correct stage')
            for index in range(4):
                h=barrier(74)
                try:
                    for _ in range(index):h.next()
                    BF.reject(h);out=BF.drain(h,10)
                    verify(fds,args,events,pub,out,10,8,(1,index+1,index,index,0))
                finally:h.close();clear()
            ok('real recovery failures at four original sync boundaries retain verified non-success')
            for index,exists in ((4,False),(5,True),(6,True)):
                h=barrier(74)
                try:
                    for _ in range(index):h.next()
                    h.fail(6);assert q.exists()==exists and not target.exists()
                    if exists:assert BF.read_exact(q)==first
                finally:h.close();clear()
            ok('real first-tier publication sync failures distinguish prelink absence and postlink evidence')
            for index in (7,8):
                h=barrier(74)
                try:
                    for _ in range(index):h.next()
                    BF.reject(h);out=BF.drain(h,10)
                    j=index-7;verify(fds,args,events,pub,out,10,0,final_status=8,resync_phase=(1,j+1,j,j))
                finally:h.close();clear()
            ok('real second-tier supervisor sync faults propagate verified non-success after successful recovery')
            for index,exists in ((9,False),(10,True),(11,True),(12,True),(13,True)):
                h=barrier(74)
                try:
                    for _ in range(index):h.next()
                    h.fail(8);assert BF.read_exact(q)==first and target.exists()==exists
                    if exists:assert BF.read_exact(target)==expected_now()
                finally:h.close();clear()
            ok('real second-tier publication and final sync faults preserve completed evidence only')
            h=barrier(322)
            try:
                for _ in range(4):h.next()
                q.write_bytes(bytes([first[0]^1])+first[1:])
                h.finish(7,b'');assert not target.exists()
            finally:h.close();clear()
            ok('first-tier evidence mutation before independent inspection suppresses handoff')
            h=barrier(322)
            try:
                for _ in range(5):h.next()
                q.rename(events/'old');AJ.place(q,first)
                h.resume(h.id);out=BF.drain(h,10)
                # Native second-tier refusal uses the OLD identity observed by AV;
                # inspect payload against that admitted historical context.
                old=events/'old';st=old.stat()
                ctx=[n,tok,'0','event',first[-32:].hex(),str(st.st_dev),str(st.st_ino)]
                want=BD.AZ.expected(fd,afd,ofd,ctx,13,BD.AX.ZERO)
                assert BF.read_exact(target)==want and out==BD.want(target,want,2560)
            finally:h.close();clear();(events/'old').unlink()
            ok('same-byte first-tier inode replacement after inspection yields verified non-success')
            for sig,code in ((signal.SIGINT,130),(signal.SIGTERM,143)):
                h=barrier(322)
                try:os.kill(h.pid,sig);assert BF.drain(h,code)==b'' and not q.exists()
                finally:h.close()
            h=barrier(322,[*args[:-1],'1'])
            try:time.sleep(1.2);assert BF.drain(h,4)==b'' and not q.exists()
            finally:h.close()
            ok('actual cancellation and monotonic deadline with held child')
            h=barrier(322)
            try:h.crash();assert os.read(h.rd,65536)==b'' and not q.exists()
            finally:h.close()
            ok('actual parent SIGKILL with held sealed child yields no completion')
            h=barrier(275,parent_only=True)
            try:h.fail(14);assert BF.read_exact(q)==first and BF.read_exact(target)==expected_now()
            finally:h.close();clear()
            h=barrier(60,parent_only=True)
            try:
                assert os.read(h.rd,65536)==BD.want(target,expected_now(),0);h.crash()
            finally:h.close();clear()
            ok('final delivery fault and complete report followed by SIGKILL remain distinct from completion')
            lock=os.open(d,os.O_RDONLY|os.O_DIRECTORY)
            try:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                busy=[n,'0'*64,'event','final','10'];out=invoke(10,busy)
                verify(fds,busy,events,pub,out,10,12)
            finally:os.close(lock);clear()
            stale=[n,'0'*64,'event','final','10'];out=invoke(10,stale)
            verify(fds,stale,events,pub,out,10,13);clear()
            ok('actual lease busy and stale-token outcomes preserve non-success through both tiers')
            h=barrier(72,parent_only=True,cls=BF.SealGate)
            try:
                h.resume(h.id);out=BF.drain(h,0)
                verify(fds,args,events,pub,out)
                assert len(h.commands)==10,h.commands
                for i in range(0,10,2):
                    f,c,m=h.commands[i];g,k,_=h.commands[i+1]
                    assert f==g and (c,m,k)==(1033,15,1034)
            finally:h.close();clear()
            ok('actual four image and one envelope memfd seal masks verified')
            long=[n,tok,'x'*64,'z'*64,'10'];out=invoke(0,long)
            verify(fds,long,events,pub,out)
            ok('maximum canonical first and second publication names through native handoff')
        finally:
            for f in (*fds,image):os.close(f)
    report.write_text('\n'.join(rows)+'\n')
if __name__=='__main__':main(*(Path(x).resolve() for x in sys.argv[1:]))
