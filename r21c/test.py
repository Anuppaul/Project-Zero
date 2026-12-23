"""Independent format oracle, native functional and interruption tests."""
import struct,subprocess as sp,tempfile,os,signal,time,random,concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parent
MAGIC=b'PZTV1\0\0\0'; CURRENT='versions.pzt'; PENDING='.pz-txn-pending'
TABLE=[]
for i in range(256):
    c=i
    for _ in range(8):c=(c>>1)^(0x82f63b78 if c&1 else 0)
    TABLE.append(c)
def crc(data):
    c=0xffffffff
    for b in data:c=(c>>8)^TABLE[(c^b)&255]
    return c^0xffffffff
assert crc(b'123456789')==0xe3069283
def rec(gen,changes):
    a=bytearray(4096);struct.pack_into('<Q I 4s',a,0,gen,len(changes),b'PZT1')
    for i,(key,val) in enumerate(sorted(changes.items())):
        o=16+256*i;struct.pack_into('<QII',a,o,key,0xffffffff if val is None else len(val),0)
        if val is not None:a[o+16:o+16+len(val)]=val
    struct.pack_into('<I',a,4092,crc(a[:4092]));return bytes(a)
def image(records):return MAGIC+struct.pack('<Q',len(records))+b''.join(records)
def query(gen,key):return struct.pack('<QQ',gen,key)
LATEST=2**64-1
def run(app,d,data=b'',status=0,expected=b'',exe=None):
    p=sp.run([exe or ROOT/app,d],input=data,capture_output=True,timeout=10)
    assert (p.returncode,p.stdout,p.stderr)==(status,expected,b''),(app,p.returncode,p.stdout[:40],p.stderr,status,expected[:40])
def state(d,records):
    d=Path(d)
    if records:
        assert (d/CURRENT).read_bytes()==image(records)
        run('check',d);run('snapshot',d,expected=image(records))
    else:
        assert not (d/CURRENT).exists();run('check',d,status=4)
def functional():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for app in ['check','recover','snapshot']:run(app,d,status=4)
        run('get',d,query(LATEST,1),4)
        a=rec(1,{1:b'one',2:b'two',3:b''});b=rec(2,{1:b'new',2:None,4:bytes(range(240))})
        run('commit',d,a);state(d,[a])
        run('commit',d,b);state(d,[a,b])
        for g,k,v in [(1,1,b'one'),(1,2,b'two'),(1,3,b''),(2,1,b'new'),(LATEST,4,bytes(range(240))),(LATEST,3,b'')]:run('get',d,query(g,k),expected=v)
        for g,k in [(2,2),(1,4),(0,1),(3,1),(LATEST,99)]:run('get',d,query(g,k),4)
        run('get',d,query(1,0),1);run('get',d,b'x',1)
        run('commit',d,b,5);run('commit',d,rec(4,{1:b'future'}),5)
        for raw in [b'',a[:-1],a+b,a[:-1]+bytes([a[-1]^1])]:run('commit',d,raw,1)
        base=rec(3,{1:b'x',2:b'y'})
        for off,fmt,val in [(8,'I',0),(8,'I',16),(12,'I',0),(16,'Q',0),(272,'Q',1),(24,'I',241),(28,'I',1)]:
            x=bytearray(base);struct.pack_into('<'+fmt,x,off,val);struct.pack_into('<I',x,4092,crc(x[:4092]));run('commit',d,x,1)
        state(d,[a,b])
        for data in [image([a,b])[:-1],image([a,b])[:-4096],image([a,b])+b'x',image([a,rec(3,{1:b'x'})]),b'X'+image([a,b])[1:]]:
            (d/CURRENT).write_bytes(data)
            for app in ('check','recover','snapshot','get','commit'):run(app,d,base if app=='commit' else query(2,1),1)
            assert (d/CURRENT).read_bytes()==data
        (d/CURRENT).write_bytes(image([a,b]));(d/PENDING).write_bytes(b'junk');run('recover',d);assert not (d/PENDING).exists()
        # two conflicting writers; exactly one valid atomic generation
        c=rec(3,{1:b'A',2:b'A'});e=rec(3,{1:b'B',2:b'B'})
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            statuses=list(pool.map(lambda r:sp.run([ROOT/'commit',d],input=r,capture_output=True).returncode,[c,e]))
        assert sorted(statuses)==[0,5]
        winner=[c,e][statuses.index(0)];state(d,[a,b,winner])
        # readers while the next generation is published: complete snapshot only
        nxt=rec(4,{1:b'next',2:b'next'})
        with concurrent.futures.ThreadPoolExecutor(8) as pool:
            jobs=[pool.submit(sp.run,[ROOT/'snapshot',d],capture_output=True) for _ in range(20)]
            w=pool.submit(sp.run,[ROOT/'commit',d],input=nxt,capture_output=True)
            assert w.result().returncode==0
            for j in jobs:
                p=j.result();assert p.returncode==0 and p.stdout in (image([a,b,winner]),image([a,b,winner,nxt]))
        state(d,[a,b,winner,nxt])
        # max capacity and maximum entries
        records=[rec(i,{k:bytes([i%256])*240 for k in range(1,16)}) for i in range(1,257)]
        (d/CURRENT).write_bytes(image(records[:-1]));run('commit',d,records[-1]);state(d,records)
        run('commit',d,rec(257,{1:b'full'}),6);state(d,records)
        run('get',d,query(1,15),expected=b'\x01'*240);run('get',d,query(LATEST,15),expected=b'\0'*240)
        # non-regular current and symlink rejection
        (d/CURRENT).unlink();os.mkfifo(d/CURRENT);run('check',d,status=1);(d/CURRENT).unlink()
        (d/CURRENT).symlink_to('/dev/null');run('check',d,status=1)
    print('Functional/history/CAS/corruption/capacity/concurrent-reader and writer tests PASS')
STOP='9C 50 51 52 56 57 4150 4151 4152 4153 B827000000 0F05 89C7 BE13000000 B83E000000 0F05 415B415A41594158 5F5E5A5958 9D'
def variant(tmp,name,needle,replacement):
    src=(ROOT/'lib/txn.z').read_text();assert src.count(needle)==1,needle
    prefix=(ROOT.parent/'r21/lib/io.z').read_text()+(ROOT.parent/'r21b/lib/store.z').read_text().split(':.dC ')[0]
    raw=prefix+src.replace(needle,replacement)+(ROOT/'app/commit.z').read_text()
    p=Path(tmp)/name;p.write_bytes(sp.check_output([ROOT.parent/'r20b/zero-cli'],input=raw.encode()));p.chmod(0o700);return p
def kill_at(exe,d,data):
    with tempfile.TemporaryFile() as f:
        f.write(data);f.seek(0);p=sp.Popen([exe,d],stdin=f)
        try:
            end=time.monotonic()+5
            while time.monotonic()<end:
                pid,s=os.waitpid(p.pid,os.WUNTRACED|os.WNOHANG)
                if pid:
                    assert os.WIFSTOPPED(s) and os.WSTOPSIG(s)==signal.SIGSTOP,(exe,s)
                    p.kill();assert p.wait(timeout=5)==-signal.SIGKILL;return
                time.sleep(.001)
            raise AssertionError('checkpoint timeout')
        finally:
            if p.returncode is None:p.kill();p.wait()
def interruption():
    stages=[('open','4489E7 /.dT 4885C0','/.dT',False),('write','4C89EA /.iW 85C0 0F85%.vw','/.iW',False),
      ('file-sync','89DF /.dS 4885C0','/.dS',False),('close','89DF /.dX 4885C0','/.dX',False),
      ('rename','4489E7 /.dA 4885C0','/.dA',True),('dir-sync','4489E7 /.dS 4885C0 0F88%.vB','/.dS',True)]
    a=rec(1,{1:b'old',2:b'old'});count=0
    with tempfile.TemporaryDirectory() as tmp:
        for name,needle,call,published in stages:
            for after in (False,True):
                hook=call+' '+STOP if after else STOP+' '+call
                exe=variant(tmp,name+str(after),needle,needle.replace(call,hook))
                for prev in ([],[a]):
                    with tempfile.TemporaryDirectory() as td:
                        d=Path(td)
                        if prev:run('commit',d,a)
                        b=rec(len(prev)+1,{1:b'new',2:b'new'})
                        kill_at(exe,d,b)
                        expected=prev+[b] if published and (after or name=='dir-sync') else prev
                        state(d,expected);run('recover',d,status=0 if expected else 4);state(d,expected)
                        assert not (d/PENDING).exists();count+=1
        print(count,'real SIGKILL cases at exact native publication checkpoints PASS')
        for name,needle,call,published in stages:
            replacement='B801000000' if call=='/.iW' else '48C7C0FBFFFFFF'
            exe=variant(tmp,'fail-'+name,needle,needle.replace(call,replacement))
            with tempfile.TemporaryDirectory() as td:
                d=Path(td);run('commit',d,a);b=rec(2,{1:b'new',2:b'new'})
                run('commit',d,b,2 if published else 1,exe=exe)
                expected=[a,b] if name=='dir-sync' else [a];state(d,expected);run('recover',d);state(d,expected)
        print(len(stages),'simulated syscall result failures PASS')
def persisted_images():
    # Model allowed durable namespace images; not physical power-cut evidence.
    a=rec(1,{1:b'old',2:b'old'});b=rec(2,{1:b'new',2:b'new'});n=0
    for old in ([],[a]):
        new=old+[rec(len(old)+1,{1:b'new',2:b'new'})]
        for current in (old,new):
            for pending in (None,b'',image(new)[:1],image(new)[:2048],image(new)[:-1],image(new)):
                with tempfile.TemporaryDirectory() as td:
                    d=Path(td)
                    if current:(d/CURRENT).write_bytes(image(current))
                    if pending is not None:(d/PENDING).write_bytes(pending)
                    run('recover',d,status=0 if current else 4);state(d,current);assert not (d/PENDING).exists();n+=1
    print(n,'synthetic persisted namespace images recovered; NOT actual power loss')
if __name__=='__main__':functional();interruption();persisted_images()
