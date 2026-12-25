"""Independent transaction oracle, actual MCP save, and native process recovery."""
import asyncio,csv,fcntl,hashlib,json,os,random,resource,shutil,signal,stat,struct,subprocess as sp,sys,tempfile,time
from pathlib import Path
from sdk import ROOT,extract
sys.path.insert(0,str(ROOT.parent/'r24b'))
from client import params,result
from mcp import ClientSession
from mcp.client.stdio import stdio_client
def crc(data):
 c=0xffffffff
 for x in data:
  c^=x
  for _ in range(8):c=(c>>1)^(0x82f63b78 if c&1 else 0)
 return c^0xffffffff
def record(g,i,value):
 r=bytearray(4096);struct.pack_into('<QI4sQII',r,0,g,1,b'PZT1',i,0xffffffff if value is None else len(value),0)
 if value is not None:r[32:32+len(value)]=value
 struct.pack_into('<I',r,4092,crc(r[:4092]));return bytes(r)
def snapshot(records):
 return b'PZTV1\0\0\0'+struct.pack('<Q',len(records))+b''.join(records)
def invoke(exe,sdk,store,*args,**kw):
 return sp.run([exe,sdk,store,*args],input=b'',capture_output=True,timeout=10,**kw)
async def save_all(versions,out):
 saved={}
 async with stdio_client(params(out)) as (read,write):
  async with ClientSession(read,write) as s:
   init=await s.initialize();assert init.serverInfo.name=='Project Zero native authoring'
   assert {x.name for x in (await s.list_tools()).tools}=={'pz_contract','pz_validate','pz_save'}
   assert result(await s.call_tool('pz_contract'))['receiver']=='R24-A native pz-decode'
   for v in versions:
    m=json.loads((ROOT/f'app/notevault-v{v}.json').read_text());b=(ROOT/f'app/notevault-v{v}').read_bytes();digest=hashlib.sha256(b).hexdigest()
    d=result(await s.call_tool('pz_validate',{'manifest':m}));assert d['sha256']==digest and not d['executed']
    d=result(await s.call_tool('pz_save',{'manifest':m,'sha256':digest}));p=Path(d['path']);assert p.read_bytes()==b and stat.S_IMODE(p.stat().st_mode)==0o600 and not d['executed']
    # Explicit fixture authorization by test harness; never chmod server output.
    dst=out/f'v{v}';shutil.copyfile(p,dst);dst.chmod(0o700);saved[v]=dst
 return saved
def main(versions,out):
 rows=[]
 def ok(case,impl):rows.append((case,impl,'PASS'))
 def expect(exe,sdk,store,args,code=0,data=b'',label=None):
  r=invoke(exe,sdk,store,*args);assert (r.returncode,r.stdout,r.stderr)==(code,data,b''),(exe,args,r,code,data)
  ok(label or ' '.join(str(s)[:45] for s in args),exe.name)
 with tempfile.TemporaryDirectory() as td:
  t=Path(td);sdk=extract(t/'sdk');root=t/'out';root.mkdir(mode=0o700)
  saved=asyncio.run(save_all(versions,root));ok('actual MCP handshake/list/contract','R24-B SDK')
  for v in versions:
   ok(f'v{v} exact digest validated and explicitly saved mode 0600','MCP/native')
   heads=[saved[v]]
   for opt in ('O0','O3'):
    exe=t/f'v{v}-C-{opt}';sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-s','-'+opt,f'-DV2={v-1}',ROOT/'app/notevault.c','-o',exe],check=True);heads.append(exe)
   rng=random.Random(2403)
   changes=[(1,b'first note'),(2,b''),(1,b'updated note'),(2,b'X'*240),(2**64-1,b'max id')]+[(rng.randrange(1,8),bytes(rng.randrange(1,256) for _ in range(rng.randrange(0,241)))) for _ in range(25)]
   if v==2:changes += [(1,None),(5,None),(1,b'restored')]
   for exe in heads:
    store=t/(exe.name+'-store');store.mkdir(mode=0o700);journal=[];state={}
    expect(exe,sdk,store,('get','latest','1'),4)
    for g,(key,value) in enumerate(changes,1):
     args=('delete',str(g),str(key)) if value is None else ('put',str(g),str(key),value)
     expect(exe,sdk,store,args,label=f'v{v} transaction {g}')
     journal.append(record(g,key,value));state[key]=value
     assert (store/'versions.pzt').read_bytes()==snapshot(journal);ok(f'v{v} exact journal {g}',exe.name)
     expect(exe,sdk,store,('get','latest',str(key)),4 if value is None else 0,b'' if value is None else value,label=f'v{v} latest {g}')
    expect(exe,sdk,store,('get','1','1'),0,b'first note')
    expect(exe,sdk,store,('get','2','2'),0,b'')
    expect(exe,sdk,store,('get','4','2'),0,b'X'*240)
    expect(exe,sdk,store,('get','5',str(2**64-1)),0,b'max id')
    expect(exe,sdk,store,('check',))
    before=(store/'versions.pzt').read_bytes()
    for args in [('put','1','1','conflict'),('put','256','1','future')]:expect(exe,sdk,store,args,5)
    invalid=[(),('put','1','1'),('get','latest','1','extra'),('check','extra'),('recover','extra'),('Put','1','1','x'),('put','01','1','x'),('put','0','1','x'),('put','257','1','x'),('put','1','+1','x'),('put','1','-1','x'),('put','1','0','x'),('put','1','01','x'),('put','1',str(2**64),'x'),('put','1','1','x'*241),('get','LATEST','1'),('get','latest',''),('get','latest','1a'),('get','latest','18446744073709551616')]
    if v==1:invalid.append(('delete','1','1'))
    else:invalid.extend([('delete','1','1','x'),('delete','0','1')])
    for args in invalid:expect(exe,sdk,store,args,1)
    assert (store/'versions.pzt').read_bytes()==before;ok(f'v{v} invalid inputs preserve snapshot',exe.name)
    expect(exe,sdk,store,('get','latest','9999'),4)
    # Recovery rejects corrupt current; pending never promoted.
    (store/'.pz-txn-pending').write_bytes(b'not a journal')
    expect(exe,sdk,store,('recover',));assert not (store/'.pz-txn-pending').exists() and (store/'versions.pzt').read_bytes()==before;ok(f'v{v} pending discarded',exe.name)
    corrupt=bytearray(before);corrupt[-4]^=1;(store/'versions.pzt').write_bytes(corrupt)
    expect(exe,sdk,store,('check',),1);expect(exe,sdk,store,('get','latest','1'),1);expect(exe,sdk,store,('recover',),1)
    assert (store/'versions.pzt').read_bytes()==corrupt;ok(f'v{v} corrupt current not repaired/promoted',exe.name)
    (store/'versions.pzt').write_bytes(before)
   # real partially written pending after kernel SIGXFSZ, and real SIGKILL with SDK blocked by cooperating lock
   exe=saved[v];store=t/f'crash-{v}';store.mkdir(mode=0o700)
   expect(exe,sdk,store,('put','1','1','original'))
   before=(store/'versions.pzt').read_bytes()
   try:
    r=invoke(exe,sdk,store,'put','2','1','interrupted',preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_FSIZE,(5000,5000)))
    assert r.returncode==-signal.SIGXFSZ and (store/'.pz-txn-pending').stat().st_size==5000 and (store/'versions.pzt').read_bytes()==before
    ok(f'v{v} real SIGXFSZ partial pending','native SDK')
   finally:expect(exe,sdk,store,('recover',))
   assert not (store/'.pz-txn-pending').exists() and (store/'versions.pzt').read_bytes()==before;ok(f'v{v} recovery exact old snapshot','native SDK')
   fd=os.open(store,os.O_DIRECTORY);fcntl.flock(fd,fcntl.LOCK_EX)
   q=sp.Popen([exe,sdk,store,'put','2','1','killed'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
   try:
    for _ in range(200):
     try:
      if os.readlink(f'/proc/{q.pid}/exe').endswith('/store-commit'):break
     except OSError:pass
     time.sleep(.005)
    else:raise AssertionError('SDK exec not observed')
    assert q.poll() is None;q.kill();assert q.wait(timeout=5)==-signal.SIGKILL
   finally:
    if q.poll() is None:q.kill();q.wait()
    q.communicate();fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
   expect(exe,sdk,store,('recover',));assert (store/'versions.pzt').read_bytes()==before;ok(f'v{v} real SIGKILL while locked preserves old snapshot','native SDK')
   expect(exe,sdk,store,('put','2','1','retried'));expect(exe,sdk,store,('get','latest','1'),0,b'retried')
   # Real concurrent optimistic generation race.
   a=sp.Popen([exe,sdk,store,'put','3','1','A'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
   b=sp.Popen([exe,sdk,store,'put','3','1','B'],stdin=sp.DEVNULL,stdout=sp.PIPE,stderr=sp.PIPE)
   a.communicate(timeout=10);b.communicate(timeout=10);assert sorted([a.returncode,b.returncode])==[0,5]
   expect(exe,sdk,store,('get','latest','1'),0,b'A' if a.returncode==0 else b'B');ok(f'v{v} optimistic concurrent CAS','native SDK')
   # Actual isolated runtime from saved fixture and exact SDK bytes.
   jail=t/f'jail-{v}';jail.mkdir();shutil.copytree(sdk,jail/'bin');(jail/'store').mkdir();shutil.copy2(exe,jail/'notevault')
   for args,code,want in [(('put','1','77','isolated'),0,b''),(('get','latest','77'),0,b'isolated'),(('check',),0,b''),(('recover',),0,b'')]:
    r=sp.run(['unshare','-Urnpf','--kill-child','chroot',jail,'/notevault','/bin','/store',*args],capture_output=True,timeout=10);assert (r.returncode,r.stdout,r.stderr)==(code,want,b''),r;ok(f'v{v} isolated '+args[0],'MCP/native SDK')
   if v==2:
    # Upgrade existing v1 store without migration or reset, then tombstone.
    store=t/'upgrade';store.mkdir();expect(saved[1],sdk,store,('put','1','9','old'))
    expect(exe,sdk,store,('get','latest','9'),0,b'old');expect(exe,sdk,store,('delete','2','9'));expect(exe,sdk,store,('get','latest','9'),4);expect(exe,sdk,store,('get','1','9'),0,b'old');expect(saved[1],sdk,store,('get','1','9'),0,b'old')
    ok('v1 -> v2 real on-disk upgrade with historical value','native SDK')
    capacity=t/'capacity';capacity.mkdir();records=[]
    for g in range(1,257):
     val=str(g).encode();expect(exe,sdk,capacity,('put',str(g),'1',val),label=f'capacity generation {g}');records.append(record(g,1,val))
    before=snapshot(records);assert (capacity/'versions.pzt').read_bytes()==before;ok('full 256 generation exact snapshot','native SDK')
    expect(exe,sdk,capacity,('get','1','1'),0,b'1');expect(exe,sdk,capacity,('get','latest','1'),0,b'256')
    expect(exe,sdk,capacity,('put','256','1','conflict'),5);expect(exe,sdk,capacity,('put','257','1','overflow'),1)
    assert (capacity/'versions.pzt').read_bytes()==before;ok('capacity refusal preserves full store','native SDK')
 with out.open('w',newline='') as f:w=csv.writer(f);w.writerow(('case','implementation','result'));w.writerows(rows)
 print(len(rows),'case groups passed')
if __name__=='__main__':main([1] if '--v1' in sys.argv else [1,2],Path(sys.argv[1]))
