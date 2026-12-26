"""External read-only dependency/ELF inventory and observed process mappings.
Absolute paths, PIDs, inode values, private env and raw maps never published.
"""
if not __debug__:raise RuntimeError("Do not run acceptance tools with Python optimization enabled.")
import argparse,base64,collections,hashlib,importlib.metadata as md,json,os,pathlib,selectors,struct,subprocess as sp,sys,time
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from lab_setup import dirs,CONTROL,OVERLAY,KIT,ACTIVE,LEGACY,launcher,native,exact,ROOT
def elf(b):
 if not b.startswith(b'\x7fELF'):return None
 assert b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<H',b,18)[0]==62
 phoff=struct.unpack_from('<Q',b,32)[0];size,num=struct.unpack_from('<HH',b,54);assert size==56
 ph=[struct.unpack_from('<IIQQQQQQ',b,phoff+i*size) for i in range(num)]
 loads=[p for p in ph if p[0]==1];assert loads and all(not (p[1]&2 and p[1]&1) for p in loads)
 interp=[b[p[2]:p[2]+p[5]].rstrip(b'\0').decode() for p in ph if p[0]==3]
 dyn=[p for p in ph if p[0]==2];needed=[]
 if dyn:
  assert len(dyn)==1;d=dyn[0];tags=[]
  for off in range(d[2],d[2]+d[5],16):
   t,v=struct.unpack_from('<qQ',b,off)
   if not t:break
   tags.append((t,v))
  table=next(v for t,v in tags if t==5);stsize=next(v for t,v in tags if t==10)
  seg=next(p for p in loads if p[3]<=table and table+stsize<=p[3]+p[5]);off=seg[2]+table-seg[3];strings=b[off:off+stsize]
  for t,v in tags:
   if t==1:needed.append(strings[v:strings.index(0,v)].decode())
 return {'kind':'dynamic' if dyn or interp else 'static','direct_needed':needed,'interpreter':interp[0] if interp else None}
def elf_inventory(base):
 c,p,a,r=dirs(base);roots={'control':c/CONTROL,'overlay':c/OVERLAY,'launch':c/KIT,'managed-current':p/ACTIVE,'managed-rc2':p/LEGACY,'release':r}
 rows=[]
 for label,root in roots.items():
  for q in sorted(root.rglob('*')):
   if not q.is_file():continue
   b=q.read_bytes();e=elf(b)
   if e:rows.append({'plane':label,'relative_path':q.relative_to(root).as_posix(),'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'mode':q.stat().st_mode&0o777,**e})
 q=ROOT/'r28q/dbes-release-run';b=q.read_bytes();rows.append({'plane':'standalone-bootstrap','relative_path':q.name,'size':len(b),'sha256':hashlib.sha256(b).hexdigest(),'mode':q.stat().st_mode&0o777,**elf(b)})
 uniq={e['sha256']:e['size'] for e in rows}
 return {'elf_path_count':len(rows),'elf_path_bytes':sum(e['size'] for e in rows),'unique_elf_count':len(uniq),'unique_elf_bytes':sum(uniq.values()),
 'static_count':sum(e['kind']=='static' for e in rows),'dynamic_count':sum(e['kind']=='dynamic' for e in rows),'executable_mode_count':sum(bool(e['mode']&0o111) for e in rows),'rows':rows}
def closure():
 wanted={'mcp':set()};done={};edges=set();issues=[]
 while True:
  pend=next((n for n,x in sorted(wanted.items()) if n not in done or done[n]!=x),None)
  if pend is None:break
  extras=set(wanted[pend]);done[pend]=extras
  try:d=md.distribution(pend)
  except md.PackageNotFoundError:issues.append({'package':pend,'issue':'missing distribution'});continue
  for item in d.requires or []:
   r=Requirement(item)
   if r.marker and not any(r.marker.evaluate({'extra':e}) for e in ['' ,*sorted(extras)]):continue
   n=canonicalize_name(r.name);wanted.setdefault(n,set()).update(r.extras);edges.add((pend,n,str(r.specifier)))
   try:
    v=md.version(n)
    if r.specifier and not r.specifier.contains(v,prereleases=True):issues.append({'package':pend,'requirement':str(r),'issue':'version mismatch'})
   except md.PackageNotFoundError:pass
 return wanted,edges,issues
def dependencies():
 wanted,edges,issues=closure();rows=[];seen={}
 for n in sorted(wanted):
  try:d=md.distribution(n)
  except md.PackageNotFoundError:continue
  files=list(d.files or []);hashed=unhashed=verified=total=missing=0;licenses=set()
  for f in files:
   name=str(f)
   # RECORD names are public package-relative inventory; no absolute paths.
   if pathlib.PurePosixPath(name).is_absolute():issues.append({'package':n,'issue':'absolute RECORD member'});continue
   p=pathlib.Path(d.locate_file(f))
   h=f.hash
   if h:hashed+=1
   else:unhashed+=1
   if not p.is_file():
    if h:issues.append({'package':n,'member':name,'issue':'hashed RECORD member missing'});missing+=1
    continue
   try:
    st=p.stat();total+=st.st_size;seen[(st.st_dev,st.st_ino)]=st.st_size
    if h:
     digest=hashlib.new(h.mode)
     with p.open('rb') as i:
      for chunk in iter(lambda:i.read(65536),b''):digest.update(chunk)
     actual=base64.urlsafe_b64encode(digest.digest()).decode().rstrip('=')
     if actual!=h.value or (f.size is not None and st.st_size!=f.size):issues.append({'package':n,'member':name,'issue':'RECORD digest or size mismatch'})
     else:verified+=1
   except (OSError,ValueError):issues.append({'package':n,'member':name,'issue':'RECORD read failure'})
   if 'licen' in name.lower() or 'copying' in name.lower():licenses.add(name)
  license_expression=d.metadata.get('License-Expression')
  rows.append({'name':n,'version':d.version,'extras':sorted(wanted[n]),'record_entries':len(files),'hashed':hashed,'verified':verified,'unhashed':unhashed,'missing_hashed':missing,'present_file_bytes':total,'license_expression':license_expression,'license_file_refs':sorted(licenses)})
 return {'root':'mcp','package_count':len(rows),'edge_count':len(edges),'edges':[{'from':a,'to':b,'specifier':c} for a,b,c in sorted(edges)],'hashed_record_entries':sum(r['hashed'] for r in rows),'verified_record_entries':sum(r['verified'] for r in rows),
  'present_file_bytes_sum':sum(r['present_file_bytes'] for r in rows),'unique_present_file_bytes':sum(seen.values()),'issues':issues,'packages':rows,'attestation':'Installed RECORD consistency only; no independent wheel hashes, vulnerability or legal attestation.'}
def maps(pid):
 rows=collections.defaultdict(lambda:[0,0]);seen={};paths={}
 for line in pathlib.Path(f'/proc/{pid}/maps').read_text().splitlines():
  parts=line.split(maxsplit=5)
  if len(parts)<6:continue
  addr,perms,_,dev,ino,path=parts
  if not path.startswith('/') or path.startswith('/memfd:'):continue
  lo,hi=(int(x,16) for x in addr.split('-'));name=pathlib.Path(path.removesuffix(' (deleted)')).name
  rows[name][0]+=hi-lo;rows[name][1]+=1
  try:
   s=pathlib.Path(path.removesuffix(' (deleted)')).stat();seen[(s.st_dev,s.st_ino)]=s.st_size;paths[name]=s.st_size
  except OSError:pass
 return {'mapped_file_virtual_bytes':sum(v[0] for v in rows.values()),'unique_mapped_file_bytes_on_disk':sum(seen.values()),'mapped_file_names':sorted(({'name':n,'mapped_virtual_bytes':v[0],'segments':v[1],'on_disk_bytes':paths.get(n)} for n,v in rows.items()),key=lambda x:x['name'])}
def mapped(base):
 c,p,a,_=dirs(base);gate=c/OVERLAY/'r28l/dbes-control-run'
 before=native(base,'author-authority-snapshot')
 # Empty pipe kept open: trusted signed transition validates but cannot get
 # any request bytes. Capture loaded native libraries, then EOF forces refusal.
 z=sp.Popen(['/bin/bash','-c','exec 3<"$1" 4<"$2" 5<"$3"; exec "$4" transition-activate','native',c,p,a,gate],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':''})
 observed=None
 try:
  until=time.monotonic()+8
  while time.monotonic()<until and z.poll() is None:
   try:data=maps(z.pid)
   except PermissionError:observed={'status':'BLOCKED','reason':'proc maps access denied; no policy bypass'};break
   except FileNotFoundError:break
   names={x['name'] for x in data['mapped_file_names']}
   if any(n.startswith('libsodium.so') for n in names) and any(n.startswith('libc.so') for n in names):observed={'status':'PASS',**data};break
   time.sleep(.01)
  out,err=z.communicate(timeout=35);assert (z.returncode,out,err)==(1,b'',b'') and native(base,'author-authority-snapshot')==before
 finally:
  if z.poll() is None:z.kill();z.wait()
 if observed is None:observed={'status':'BLOCKED','reason':'library mapping not observable before process exit or deadline'}
 # Observe the actual optional isolated Python MCP host after negotiation.
 outdir=base/'dependency-out';outdir.mkdir(mode=0o700,exist_ok=True);assert not list(outdir.iterdir())
 z=sp.Popen([sys.executable,*launcher(base,outdir)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,env={'PATH':os.environ['PATH'],'LANG':'C.UTF-8'})
 try:
  msg={'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-03-26','capabilities':{},'clientInfo':{'name':'DBES-map-observer','version':'1'}}}
  z.stdin.write((json.dumps(msg)+'\n').encode());z.stdin.flush()
  with selectors.DefaultSelector() as sel:
   sel.register(z.stdout,selectors.EVENT_READ);assert sel.select(30),'MCP initialize timeout'
   response=json.loads(z.stdout.readline());assert response['id']==1 and response['result']['serverInfo']['name']=='Project Zero versioned native authoring'
  try:host={'status':'PASS',**maps(z.pid)}
  except PermissionError:host={'status':'BLOCKED','reason':'proc maps access denied; no policy bypass'}
  z.stdin.close();z.stdin=None;stdout,stderr=z.communicate(timeout=15);assert z.returncode==0 and not stdout
  assert list(outdir.iterdir())==[]
 finally:
  if z.poll() is None:z.kill();z.wait()
 exact(base)
 # Independently resolve the exact trusted native transition using its declared
 # loader's list mode; the machine-byte program itself is not invoked here.
 tool=c/CONTROL/'native/dbes-transition-11'
 e=elf(tool.read_bytes());loader=e['interpreter'];assert loader=='/lib64/ld-linux-x86-64.so.2'
 z=sp.run([loader,'--list',str(tool)],capture_output=True,text=True,timeout=15,env={'PATH':''},check=True)
 resolved={}
 for line in z.stdout.splitlines():
  for token in line.split():
   if token.startswith('/'):
    q=pathlib.Path(token)
    if q.is_file():resolved[q.name]=q.stat().st_size
 assert any(n.startswith('libsodium.so') for n in resolved)
 return {'native_transition':observed,'optional_mcp_process':host,'loader_resolved_disk_files':dict(sorted(resolved.items())),'loader_resolved_disk_bytes':sum(resolved.values()),'method':'file-backed virtual address ranges from actual /proc maps, deduplicated file disk bytes; excludes anonymous/memfd mappings; not RSS/PSS or runtime resource maximum'}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('fixture',type=pathlib.Path);ap.add_argument('report',type=pathlib.Path);a=ap.parse_args();base=a.fixture.resolve()
 report={'schema':'PZDBES-DEPENDENCY-AUDIT-1','python':'.'.join(map(str,sys.version_info[:3])),'native_ELFs':elf_inventory(base),'optional_mcp':dependencies(),'observed_mappings':mapped(base)}
 a.report.write_text(json.dumps(report,sort_keys=True,indent=2)+'\n');print(report['native_ELFs']['elf_path_count'],'ELFs;',report['optional_mcp']['package_count'],'packages;',len(report['optional_mcp']['issues']),'RECORD/dependency issues')
if __name__=='__main__':main()
