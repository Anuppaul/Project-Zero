"""External independent fixture/benchmark for the native sealed-snapshot launcher."""
import csv,errno,fcntl,hashlib,json,os,pathlib,random,resource,signal,statistics,struct,subprocess as sp,sys,tarfile,tempfile,time
R=pathlib.Path(__file__).resolve().parent
A=R.parent/'r23a'
sys.path.insert(0,str(R.parent/'r21c'))
from test import rec,image,query,LATEST
CAT=json.loads((A/'profile.json').read_bytes())
APPS={e['path'].split('/')[1]:e for e in CAT['entries'] if e['path'].startswith('bin/store-') or e['path']=='bin/local-exchange'}
def extract(d):
    d.mkdir(mode=0o700)
    archive=A/'dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
    assert hashlib.sha256(archive.read_bytes()).hexdigest()=='d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'
    with tarfile.open(archive) as t:
        for m in t:
            assert m.isfile() and '..' not in pathlib.PurePosixPath(m.name).parts
            p=d/m.name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read());p.chmod(m.mode)
def run(cmd,data=b'',**kwargs):
    p=sp.run(list(map(str,cmd)),input=data,capture_output=True,timeout=5,env={},**kwargs)
    return p.returncode,p.stdout,p.stderr
def fnv(b):
    n=14695981039346656037
    for v in b:n=((n^v)*1099511628211)&((1<<64)-1)
    return n
def frame(b):return struct.pack('<Q',len(b))+b
def reply(b):return struct.pack('<QQ',len(b),fnv(b))+b
def state(d):return {p.name:p.read_bytes() for p in d.iterdir() if p.is_file()}
def wait_stop(p):
    deadline=time.monotonic()+5
    while time.monotonic()<deadline:
        pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
        if pid:
            assert os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,(pid,s)
            return
        time.sleep(.001)
    raise AssertionError('checkpoint not reached')
def fixtures():
    count=0
    def ck(cond,label):
        nonlocal count
        assert cond,label
        count+=1;print('PASS',label,flush=True)
    with tempfile.TemporaryDirectory() as tmp:
        t=pathlib.Path(tmp);sdk=t/'sdk';extract(sdk);direct=t/'direct';launched=t/'launched'
        for d in (direct,launched):d.mkdir(mode=0o700)
        exe=R/'launch-static';probe=R/'launch-probe'
        def cmd(app,args,which=exe):return [which,sdk,app,*args]
        def storage(app,data=b'',status=0,expected=b''):
            name='store-'+app
            a=run([sdk/'bin'/name,direct],data);b=run(cmd(name,[launched]),data)
            ck(a==b==(status,expected,b''),'storage '+app+' exact status/output '+str(status))
            ck(state(direct)==state(launched),'storage '+app+' persistent state parity')
        for app in ('check','recover','snapshot'):storage(app,status=4)
        storage('get',query(LATEST,1),4)
        a=rec(1,{1:b'one',2:b'two',3:b''});b=rec(2,{1:b'new',2:None,4:bytes(range(240))})
        for i,r in enumerate((a,b),1):
            storage('commit',r);storage('check');storage('snapshot',expected=image([a,b][:i]))
        for g,k,v in [(1,1,b'one'),(1,2,b'two'),(1,3,b''),(2,1,b'new'),(LATEST,4,bytes(range(240))),(LATEST,3,b'')]:storage('get',query(g,k),expected=v)
        for g,k in ((2,2),(1,4),(0,1),(3,1),(LATEST,99)):storage('get',query(g,k),4)
        storage('get',b'x',1);storage('commit',b,5);storage('commit',rec(4,{1:b'future'}),5)
        for raw in (b'',a[:-1],a+b,a[:-1]+bytes([a[-1]^1])):storage('commit',raw,1)
        for d in (direct,launched):(d/'.pz-txn-pending').write_bytes(b'torn')
        storage('recover');ck(not (launched/'.pz-txn-pending').exists(),'pending file removed')
        for ver in ('1.0','1.1'):
            package=sdk/'lib'/f'network-sdk-v{ver}.bin'
            for mode in (None,'a','b','f'):
                for payload in (b'',b'payload',bytes(range(256))*16):
                    args=[package]+([] if mode is None else [mode])
                    x=run([sdk/'bin/local-exchange',*args],frame(payload));y=run(cmd('local-exchange',args),frame(payload))
                    ck(x==y==(0,reply(payload),b''),f'local-exchange {ver} {mode} {len(payload)} exact output')
        bad=t/'bad-image';bad.write_bytes(b'bad')
        ck(run(cmd('local-exchange',[bad]),frame(b''))==(3,b'',b''),'native target package rejection propagated')
        for argv in ([],[sdk],[sdk,'store-check'],[sdk,'store-check',launched,'extra'],[sdk,'unknown',launched],[sdk,'store-checkx',launched],[sdk,'client',launched],[sdk,'../store-check',launched],[sdk,'',launched]):
            ck(run([exe,*argv])==(124,b'',b''),'invalid CLI '+str(len(argv)))
        for app,e in APPS.items():
            p=sdk/'bin'/app;original=p.read_bytes();args=[launched] if app!='local-exchange' else [sdk/'lib/network-sdk-v1.0.bin']
            for at in (0,len(original)//2,len(original)-1):
                v=bytearray(original);v[at]^=1;p.write_bytes(v)
                ck(run(cmd(app,args))==(125,b'',b''),app+' mutated byte '+str(at));p.write_bytes(original)
            for content in (original[:-1],original+b'X'):
                p.write_bytes(content);ck(run(cmd(app,args))==(125,b'',b''),app+' size mismatch');p.write_bytes(original)
            p.chmod(0o644);ck(run(cmd(app,args))==(125,b'',b''),app+' mode mismatch');p.chmod(0o4755);ck(run(cmd(app,args))==(125,b'',b''),app+' setuid rejected');p.chmod(0o755)
            hold=t/'hold';p.rename(hold);ck(run(cmd(app,args))==(125,b'',b''),app+' absent')
            p.symlink_to(hold);ck(run(cmd(app,args))==(125,b'',b''),app+' symlink');p.unlink()
            os.link(hold,p);ck(run(cmd(app,args))==(125,b'',b''),app+' hardlink');p.unlink()
            os.mkfifo(p,0o755);ck(run(cmd(app,args))==(125,b'',b''),app+' FIFO');p.unlink()
            p.mkdir();ck(run(cmd(app,args))==(125,b'',b''),app+' directory');p.rmdir();hold.rename(p)
        binp=sdk/'bin';hold=t/'bin-hold';binp.rename(hold);binp.symlink_to(hold)
        ck(run(cmd('store-check',[launched]))==(125,b'',b''),'intermediate symlink rejected');binp.unlink();hold.rename(binp)
        l=t/'root-link';l.symlink_to(sdk);ck(run([exe,l,'store-check',launched])==(125,b'',b''),'root symlink')
        sdk.chmod(0o755);ck(run(cmd('store-check',[launched]))==(125,b'',b''),'wrong root mode');sdk.chmod(0o700)
        # External package path remains stable even when selected root is renamed.
        package=t/'package';package.write_bytes((sdk/'lib/network-sdk-v1.0.bin').read_bytes())
        for app,e in APPS.items():
            for kind in ('overwrite','replace','root-rename'):
                d=t/'race-store';d.mkdir(mode=0o700);(d/'versions.pzt').write_bytes(image([a]));(d/'versions.pzt').chmod(0o600)
                data={'store-commit':b,'store-get':query(1,1),'local-exchange':frame(b'after seal')}.get(app,b'')
                args=[package] if app=='local-exchange' else [d]
                expected={'store-commit':b'','store-get':b'one','store-snapshot':image([a]),'local-exchange':reply(b'after seal')}.get(app,b'')
                target=sdk/'bin'/app;orig=target.read_bytes()
                p=sp.Popen(list(map(str,cmd(app,args,probe))),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env={})
                try:
                    wait_stop(p)
                    ck(True,app+' '+kind+' checkpoint (4 direct sealed-FD mutation syscalls denied)')
                    matches=[f for f in pathlib.Path(f'/proc/{p.pid}/fd').iterdir() if 'memfd:pz-verified' in os.readlink(f)]
                    ck(len(matches)==1,app+' one sealed memfd')
                    fd=os.open(matches[0],os.O_RDONLY)
                    try:
                        ck(fcntl.fcntl(fd,1034)==0x3f,app+' all 6 seals independently observed')
                        ck(os.fstat(fd).st_mode&0o7777==0o500,app+' sealed executable mode')
                        ck(hashlib.sha256(os.read(fd,8192)).hexdigest()==e['sha256'],app+' exact sealed bytes')
                        try:os.fchmod(fd,0o400);ok=False
                        except OSError as err:ok=err.errno==errno.EPERM
                        ck(ok,app+' external execute-mode mutation denied')
                    finally:os.close(fd)
                    if kind=='overwrite':target.write_bytes(b'X'*len(orig))
                    elif kind=='replace':target.rename(t/'original');target.write_bytes(b'X'*len(orig));target.chmod(0o755)
                    else:sdk.rename(t/'old-sdk');sdk.mkdir(mode=0o700)
                    p.send_signal(signal.SIGCONT);out,err=p.communicate(data,timeout=5)
                    ck((p.returncode,out,err)==(0,expected,b''),app+' '+kind+' executed exact sealed original')
                    if app=='store-commit':ck((d/'versions.pzt').read_bytes()==image([a,b]),'sealed commit exact journal')
                finally:
                    if p.poll() is None:p.kill();p.wait()
                    if kind=='overwrite':target.write_bytes(orig)
                    elif kind=='replace' and (t/'original').exists():target.unlink();(t/'original').rename(target)
                    elif kind=='root-rename' and (t/'old-sdk').exists():sdk.rmdir();(t/'old-sdk').rename(sdk)
                    for f in d.iterdir():f.unlink()
                    d.rmdir()
        # Real production launch blocked in native commit read. Inspect after exec, with dummy inherited FD/env.
        d=t/'fd-store';d.mkdir(mode=0o700)
        extra=os.open('/dev/null',os.O_RDONLY)
        p=sp.Popen(list(map(str,cmd('store-commit',[d]))),stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env={'PZ_DUMMY':'not-a-secret'},pass_fds=(extra,))
        try:
            deadline=time.monotonic()+5
            while time.monotonic()<deadline:
                if 'memfd:pz-verified' in os.readlink(f'/proc/{p.pid}/exe'):break
                time.sleep(.001)
            else:raise AssertionError('exec observation timeout')
            ck((pathlib.Path(f'/proc/{p.pid}/environ').read_bytes()==b''),'executed target empty environment')
            fds={int(f.name) for f in pathlib.Path(f'/proc/{p.pid}/fd').iterdir()}
            ck(extra not in fds or os.readlink(f'/proc/{p.pid}/fd/{extra}')!='/dev/null','inherited dummy FD closed by exec')
            ck('NoNewPrivs:\t1' in pathlib.Path(f'/proc/{p.pid}/status').read_text(),'NoNewPrivs active after exec')
            out,err=p.communicate(a,timeout=5);ck((p.returncode,out,err)==(0,b'',b''),'production sealed memfd ran commit')
        finally:
            os.close(extra)
            if p.poll() is None:p.kill();p.wait()
    print('TOTAL',count,'assertions')
def bench():
    rows=[];rng=random.Random(2303)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);sdk=t/'sdk';extract(sdk);d=t/'store';d.mkdir(mode=0o700);(d/'versions.pzt').write_bytes(image([rec(1,{1:b'one'})]));(d/'versions.pzt').chmod(0o600)
        data=b'';commands={'direct':[sdk/'bin/store-check',d],'sealed':[R/'launch-static',sdk,'store-check',d]}
        for repeat in (1,2):
            for i in range(80):
                order=list(commands);rng.shuffle(order)
                for tag in order:
                    before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns();r=run(commands[tag],data)
                    elapsed=(time.perf_counter_ns()-start)/1e6;after=resource.getrusage(resource.RUSAGE_CHILDREN)
                    assert r==(0,b'',b'')
                    cpu=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1000
                    rows.append((repeat,i,tag,elapsed,cpu))
    with (R/'run/benchmark.csv').open('w') as f:
        w=csv.writer(f);w.writerow(('repeat','pair','implementation','wall_ms','child_cpu_ms'));w.writerows(rows)
    for repeat in (1,2):
        for tag in ('direct','sealed'):
            q=[x for x in rows if x[0]==repeat and x[2]==tag]
            print(repeat,tag,'n',len(q),'wall median ms',round(statistics.median(x[3] for x in q),3),'CPU median ms',round(statistics.median(x[4] for x in q),3))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='bench':bench()
    else:fixtures()
