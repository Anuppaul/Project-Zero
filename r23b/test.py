"""Independent external oracle and negative fixtures; no native code generation."""
import hashlib,json,os,pathlib,stat,subprocess,sys,tarfile,tempfile,time,random,statistics,csv
R=pathlib.Path(__file__).resolve().parent
A=R.parent/'r23a'
from oracle import baseline,entries,dirs
def unpack(root):
    root.mkdir(mode=0o700)
    # independent extraction from known frozen archive; not R23-A packager.
    path=A/'dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
    assert hashlib.sha256(path.read_bytes()).hexdigest()=='d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'
    with tarfile.open(path,'r:gz') as f:
        for t in f:
            assert t.name in entries and t.isfile()
            p=root/t.name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            p.write_bytes(f.extractfile(t).read());p.chmod(t.mode)
def native(*args,cwd=None):
    q=subprocess.run([str(R/'verify-profile'),*map(str,args)],cwd=cwd,env={},capture_output=True,timeout=3)
    assert q.stdout==q.stderr==b'',q
    return q.returncode
def fixtures():
    n=0
    def check(label,root,expected=2):
        nonlocal n
        r=native(root)
        assert r==expected,(label,r,expected)
        assert baseline(root)==(expected==0),label
        n+=1;print('PASS',label,flush=True)
    with tempfile.TemporaryDirectory() as td:
        t=pathlib.Path(td);d=t/'sdk';unpack(d);check('initial exact independent extract',d,0)
        assert native('sdk',cwd=t)==0; n+=1
        assert native('.',cwd=d)==0;n+=1
        for args in [(),(d,d),('',),(t/'absent',)]:
            want=1 if len(args)!=1 else 2
            assert native(*args)==want;n+=1
        for name,e in entries.items():
            p=d/name;old=p.read_bytes();mode=e['mode']
            for offset in sorted({0,len(old)//2,len(old)-1}):
                v=bytearray(old);v[offset]^=1;p.write_bytes(v);check(name+f' bit flip {offset}',d);p.write_bytes(old)
            p.write_bytes(old[:-1]);check(name+' truncated',d);p.write_bytes(old+b'X');check(name+' extended',d);p.write_bytes(old)
            p.chmod(mode^0o100);check(name+' changed execute permission',d);p.chmod(mode|0o4000);check(name+' special permission',d);p.chmod(mode)
            hold=t/'hold';p.rename(hold);check(name+' missing',d)
            replacement=p.with_name(p.name+'.wrong');replacement.write_bytes(old);check(name+' same-count wrong name',d);replacement.unlink()
            p.symlink_to(hold);check(name+' symlink',d);p.unlink()
            os.link(hold,p);check(name+' hardlink',d);p.unlink()
            os.mkfifo(p,mode);check(name+' FIFO',d);p.unlink()
            p.mkdir(mode=0o700);check(name+' directory in place of file',d);p.rmdir()
            hold.rename(p)
        for name in sorted(dirs):
            p=d/name
            p.chmod(0o755);check(name+' directory mode',d);p.chmod(0o700)
            extra=p/'extra';extra.write_bytes(b'');check(name+' extra file',d);extra.unlink()
            extra.mkdir();check(name+' extra directory',d);extra.rmdir()
            extra.symlink_to('absent');check(name+' extra symlink',d);extra.unlink()
            if name!='.':
                hold=t/'hold-dir';p.rename(hold);p.symlink_to(hold,target_is_directory=True);check(name+' symlink directory',d);p.unlink();hold.rename(p)
        link=t/'root-link';link.symlink_to(d,target_is_directory=True);check('root symlink',link)
        assert native(str(link)+'/')==2;n+=1
        # intermediate root path (baseline not designed to detect ancestors)
        link.unlink();link.symlink_to(t,target_is_directory=True);assert native(link/'sdk')==2;n+=1
        check('repaired exact original',d,0)
        second=t/'sdk2';unpack(second);check('second independent extract',second,0)
    print('TOTAL',n,'native test cases (oracle also checked each tree fixture)')
def bench():
    # Frozen trusted INTact tree, matched launch-to-exit + child CPU, no timing assertions.
    import resource
    n=80;rng=random.Random(2302); rows=[]
    with tempfile.TemporaryDirectory() as td:
        root=pathlib.Path(td)/'sdk';unpack(root)
        commands={'native':[str(R/'verify-profile'),str(root)],'python':[sys.executable,'-I',str(R/'oracle.py'),str(root)]}
        for repeat in range(2):
            for i in range(n):
                order=list(commands);rng.shuffle(order)
                for tag in order:
                    before=resource.getrusage(resource.RUSAGE_CHILDREN);start=time.perf_counter_ns()
                    p=subprocess.run(commands[tag],env={},capture_output=True,timeout=3)
                    wall=time.perf_counter_ns()-start;after=resource.getrusage(resource.RUSAGE_CHILDREN)
                    assert p.returncode==0 and not p.stdout and not p.stderr
                    cpu=(after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)*1000
                    rows.append((repeat+1,i,tag,wall/1e6,cpu))
    with (R/'run/benchmark.csv').open('w') as f:
        w=csv.writer(f);w.writerow(('repeat','pair','implementation','wall_ms','child_cpu_ms'));w.writerows(rows)
    for repeat in (1,2):
        for tag in ('native','python'):
            q=[x for x in rows if x[0]==repeat and x[2]==tag]
            print(repeat,tag,'n',len(q),'wall median ms',round(statistics.median(x[3] for x in q),3),'child CPU median ms',round(statistics.median(x[4] for x in q),3))
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='bench':bench()
    else:fixtures()
