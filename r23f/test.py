"""External staged admission integration and fault fixtures."""
import array,csv,errno,gzip,hashlib,io,json,os,resource,shutil,signal,socket,stat,struct,subprocess,sys,tempfile,time,statistics,tarfile
from pathlib import Path
from unittest.mock import patch
import stage as S
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r23d'))
from oracle import packet
sys.path.insert(0,str(R.parent/'r23a'))
from test_package import mutate
P=packet()
CAT,ARC,VER,LAUNCH=P[256:10372],P[10372:51384],P[51384:56261],P[56261:]
EXPECTED={e['path']:e for e in json.loads(CAT)['entries']}
EXPECTED['profile.json']={'mode':0o644,'size':len(CAT),'sha256':hashlib.sha256(CAT).hexdigest()}
COUNTS={}
def ok(label,condition=True):
    assert condition,label
    COUNTS[label]=COUNTS.get(label,0)+1
def src(data):
    f=tempfile.TemporaryFile();f.write(data);f.seek(0);return f
def stage(data,parent):
    with src(data) as f:return S.stage(f.fileno(),parent)
def names(parent):return set(p.name for p in parent.iterdir())
def denied(label,fn,parent):
    before=names(parent)
    try:fn()
    except (S.Refusal,OSError,ValueError,EOFError,tarfile.TarError,subprocess.SubprocessError):
        ok(label,names(parent)==before and (parent/'keep').read_bytes()==b'sentinel')
    else:raise AssertionError(label+' accepted')
def check_tree(path,smoke=False):
    ok('root exact namespace and mode',names(path)=={'profile','tools'} and stat.S_IMODE(path.stat().st_mode)==0o700)
    root=path/'profile';tools=path/'tools'
    ok('profile directory mode',stat.S_IMODE(root.stat().st_mode)==0o700)
    ok('exact profile file set',{str(x.relative_to(root)) for x in root.rglob('*') if x.is_file()}==set(EXPECTED))
    for directory in [x for x in root.rglob('*') if x.is_dir()]:
        ok('profile subdirectory modes',stat.S_IMODE(directory.stat().st_mode)==0o700)
    for name,e in EXPECTED.items():
        p=root/name;st=p.lstat();data=p.read_bytes()
        ok('stage profile file identity & mode',stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==e['mode'] and st.st_nlink==1 and len(data)==e['size'] and hashlib.sha256(data).hexdigest()==e['sha256'])
    ok('tools exact namespace and mode',names(tools)==set(S.TOOL_NAMES) and stat.S_IMODE(tools.stat().st_mode)==0o700)
    for name,data in zip(S.TOOL_NAMES,(VER,LAUNCH)):
        p=tools/name;st=p.lstat()
        ok('staged tool exact identity',stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o755 and st.st_nlink==1 and p.read_bytes()==data)
    if smoke:
        p=subprocess.run([sys.executable,root/'tools/smoke.py'],capture_output=True,timeout=20)
        assert p.returncode==0 and b'TOTAL 140 packaged integration assertions' in p.stdout,(p.returncode,p.stdout,p.stderr)
        ok('packaged smoke suite 140 assertions')
        payload=b'authenticated staged exchange';h=14695981039346656037
        for v in payload:h=((h^v)*1099511628211)&((1<<64)-1)
        p=subprocess.run([tools/'launch-static',root,'local-exchange',root/'lib/network-sdk-v1.0.bin'],input=struct.pack('<Q',len(payload))+payload,capture_output=True,timeout=5)
        ok('staged sealed launcher integration',(p.returncode,p.stdout,p.stderr)==(0,struct.pack('<QQ',len(payload),h)+payload,b''))
def probe_stage(parent,kind):
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'record';f.write_bytes(P)
        a,b=socket.socketpair(type=socket.SOCK_SEQPACKET)
        with a,b,f.open('rb') as stream:
            p=subprocess.Popen([R.parent/'r23e/admit-probe'],stdin=stream,stdout=b,stderr=subprocess.PIPE);b.close()
            try:
                end=time.monotonic()+5
                while True:
                    pid,status=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
                    if pid:break
                    assert time.monotonic()<end;time.sleep(.001)
                assert os.WIFSTOPPED(status)
                if kind=='overwrite':f.write_bytes(b'X'*len(P))
                elif kind=='replace':f.rename(Path(td)/'old');f.write_bytes(b'Y');(Path(td)/'old').unlink()
                else:f.unlink()
                os.kill(p.pid,signal.SIGCONT)
                assert p.communicate(timeout=5)[1]==b'' and p.returncode==0
                fd=S._receive_one(a)
                try:q=S.stage_snapshot(fd,parent);check_tree(q);shutil.rmtree(q);ok('mutated source staged original')
                finally:os.close(fd)
            finally:
                if p.poll() is None:p.kill();p.wait()
def receiver_tests():
    fd=os.memfd_create('receiver')
    try:
        for msg,n,extra in [(b'X',1,False),(b'Z',0,False),(b'Z',2,False),(b'Z',20,False),(b'ZZZ',1,False),(b'Z',1,True)]:
            a,b=socket.socketpair(type=socket.SOCK_SEQPACKET)
            with a,b:
                ancillary=[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[fd]*n))] if n else []
                b.sendmsg([msg],ancillary)
                if extra:b.sendmsg([b'Z'],[(socket.SOL_SOCKET,socket.SCM_RIGHTS,array.array('i',[fd]))])
                b.close()
                before=len(os.listdir('/proc/self/fd'))
                try:S._receive_one(a)
                except S.Refusal:ok('malformed handoff refused without leaked fd',len(os.listdir('/proc/self/fd'))==before)
                else:raise AssertionError('bad ancillary accepted')
    finally:os.close(fd)
def flip(data,i):return data[:i]+bytes([data[i]^1])+data[i+1:]
def run():
    receiver_tests()
    with tempfile.TemporaryDirectory() as td:
        parent=Path(td);(parent/'keep').write_bytes(b'sentinel')
        old=os.umask(0o777)
        try:q=stage(P,parent)
        finally:os.umask(old)
        check_tree(q,True);shutil.rmtree(q);ok('success preserves sibling',names(parent)=={'keep'})
        for kind in ('overwrite','replace','unlink'):probe_stage(parent,kind)
        # Isolated trusted toolchain contains no original release/catalog/archive/tool paths.
        with tempfile.TemporaryDirectory() as td2:
            clone=Path(td2)
            for rel in ('r23f/stage.py','r23e/admit-release','r23e/consume-release','r23a/pack.py'):
                target=clone/rel;target.parent.mkdir(exist_ok=True);shutil.copy2(R.parent/rel,target)
            p=subprocess.run([sys.executable,clone/'r23f/stage.py',parent],input=P,capture_output=True,timeout=20)
            assert p.returncode==0 and not p.stderr,(p.returncode,p.stderr)
            q=Path(p.stdout.decode().strip());check_tree(q);shutil.rmtree(q)
            ok('original release paths absent isolated stage')
        for i in range(256):denied('envelope mutations before stage',lambda i=i:stage(flip(P,i),parent),parent)
        for begin,n in ((256,len(CAT)),(10372,len(ARC)),(51384,len(VER)),(56261,len(LAUNCH))):
            for i in sorted({begin,begin+n//2,begin+n-1,*range(begin,begin+n,4093)}):
                denied('payload mutations before stage',lambda i=i:stage(flip(P,i),parent),parent)
        for data in (b'',P[:1],P[:256],P[:-1],P+b'X',P+P):
            denied('short/extended signed record',lambda data=data:stage(data,parent),parent)
        # Independent malformed archive fixtures reach reused R23-A parser directly.
        files,modes=S.verified_archive(CAT,ARC)
        for kind in ('missing','duplicate','mode','owner','time','symlink','hardlink','traversal','absolute','extra','alias','dotdot'):
            denied('archive structural fixtures',lambda kind=kind:S.verified_archive(CAT,mutate(files,modes,kind,'ABI.md')),parent)
        for data in (ARC[:-1],ARC+b'junk',gzip.compress(b'x'*(4*1024*1024+1),mtime=0),gzip.compress(gzip.decompress(ARC),mtime=999)):
            denied('archive bounds/encoding fixtures',lambda data=data:S.verified_archive(CAT,data),parent)
        denied('catalog mutation refused',lambda:S.verified_archive(flip(CAT,0),ARC),parent)
        # Unsealed and malformed snapshots never create a stage.
        with src(P) as f:denied('unsealed snapshot refused',lambda:S.stage_snapshot(f.fileno(),parent),parent)
        with src(P) as f:fd=S.admit(f.fileno())
        try:
            # A generated-name collision must leave the other entry intact.
            other=parent/('.pz-stage-'+'a'*32);other.mkdir();(other/'other').write_bytes(b'untouched')
            with patch.object(S.secrets,'token_hex',side_effect=['a'*32,'b'*32]):q=S.stage_snapshot(fd,parent)
            ok('exclusive name collision preserves other stage',(other/'other').read_bytes()==b'untouched' and q.name=='.pz-stage-'+'b'*32)
            shutil.rmtree(q);shutil.rmtree(other)
            before_fds=len(os.listdir('/proc/self/fd'))
            # Every destination-file write can fail after writing partial data.
            real=S.write_file
            for fail in range(1,34):
                count=0
                def injected(d,n,b,m):
                    nonlocal count
                    count+=1
                    if count==fail:
                        real(d,n,b[:max(1,len(b)//2)],m)
                        raise OSError(errno.ENOSPC,'simulated write failure')
                    return real(d,n,b,m)
                with patch.object(S,'write_file',injected):
                    denied('partial write cleanup',lambda:S.stage_snapshot(fd,parent),parent)
            # OS write partial returns must be retried, not silently truncate.
            real_write=os.write
            with patch.object(S.os,'write',lambda f,data:real_write(f,data[:min(127,len(data))])):
                q=S.stage_snapshot(fd,parent)
            check_tree(q);shutil.rmtree(q);ok('short writes retried successfully')
            with patch.object(S.os,'fchmod',side_effect=OSError(errno.EIO,'mode failure')):
                denied('file mode failure cleanup',lambda:S.stage_snapshot(fd,parent),parent)
            real_fill=S.fill_profile
            def corrupt_profile(root,files,modes):
                real_fill(root,files,modes)
                f=os.open('ABI.md',os.O_WRONLY,dir_fd=root)
                try:os.write(f,b'X')
                finally:os.close(f)
            with patch.object(S,'fill_profile',corrupt_profile):
                denied('native verifier mismatch cleanup',lambda:S.stage_snapshot(fd,parent),parent)
            real_check=S.check_tools
            def corrupt_tool(root,expected):
                f=os.open('launch-static',os.O_WRONLY,dir_fd=root)
                try:os.write(f,b'X')
                finally:os.close(f)
                real_check(root,expected)
            with patch.object(S,'check_tools',corrupt_tool):
                denied('tool readback mismatch cleanup',lambda:S.stage_snapshot(fd,parent),parent)
            with patch.object(S,'verify_profile',side_effect=subprocess.TimeoutExpired('verifier',10)):
                denied('verifier timeout cleanup',lambda:S.stage_snapshot(fd,parent),parent)
            with patch.object(S,'artifacts',return_value=(CAT,flip(ARC,0),VER,LAUNCH)):
                denied('archive parser failure before stage',lambda:S.stage_snapshot(fd,parent),parent)
            with patch.object(S,'write_file',side_effect=OSError(errno.ENOSPC,'write fail')),patch.object(S.shutil,'rmtree',side_effect=OSError(errno.EACCES,'cleanup fail')):
                try:S.stage_snapshot(fd,parent)
                except S.Refusal as e:ok('cleanup failure reported no success',str(e).startswith('stage cleanup failed: .pz-stage-'))
                else:raise AssertionError('cleanup failure accepted')
            rem=[x for x in parent.iterdir() if x.name.startswith('.pz-stage-')]
            ok('failed cleanup residue retained for operator',len(rem)==1)
            shutil.rmtree(rem[0])
            ok('failure matrix leaks no descriptors',len(os.listdir('/proc/self/fd'))==before_fds)
        finally:os.close(fd)
        parent.chmod(0o755)
        try:denied('insecure parent rejected',lambda:stage(P,parent),parent)
        finally:parent.chmod(0o700)
        with tempfile.TemporaryDirectory() as td2:
            link=Path(td2)/'link';link.symlink_to(parent)
            denied('symlink parent rejected',lambda:stage(P,link),parent)
            denied('missing parent rejected',lambda:stage(P,Path(td2)/'missing'),parent)
        ok('all failed stages preserve only sentinel',names(parent)=={'keep'})
    for k,v in COUNTS.items():print(k,v)
    print('TOTAL',sum(COUNTS.values()),'staging assertions; plus 140 packaged integration assertions')
def cpu():
    r=resource.getrusage(resource.RUSAGE_CHILDREN);return (r.ru_utime+r.ru_stime)*1000
def measure(which,parent,i):
    c=cpu();t=time.perf_counter_ns()
    if which=='A':
        dest=parent/f'a-{i}'
        p=subprocess.run([sys.executable,R.parent/'r23a/pack.py','extract',R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',dest],capture_output=True,timeout=15)
    else:
        p=subprocess.run([sys.executable,R/'stage.py',parent],input=P,capture_output=True,timeout=15)
        dest=Path(p.stdout.decode().strip())
    elapsed=(time.perf_counter_ns()-t)/1e6;ct=cpu()-c
    assert p.returncode==0 and not p.stderr and dest.is_dir(),(p.returncode,p.stderr)
    shutil.rmtree(dest)
    return elapsed,ct
def bench():
    with tempfile.TemporaryDirectory() as td,(R/'run/benchmark.csv').open('w',newline='') as f:
        parent=Path(td);w=csv.writer(f);w.writerow(('repeat','pair','order','A_wall_ms','F_wall_ms','A_cpu_ms','F_cpu_ms'))
        for rep in range(2):
            rows=[]
            for i in range(30):
                order=('A','F') if i%2==0 else ('F','A')
                v={k:measure(k,parent,i) for k in order}
                row=tuple(v[k][j] for j in range(2) for k in ('A','F'));rows.append(row);w.writerow((rep+1,i+1,'/'.join(order),*row))
            print('repeat',rep+1,'A/F wall then CPU medians ms',*[round(statistics.median(x),3) for x in zip(*rows)])
if __name__=='__main__':
    if sys.argv[1:]==['bench']:bench()
    else:run()
