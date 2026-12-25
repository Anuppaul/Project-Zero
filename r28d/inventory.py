"""External deterministic dependency and provenance evidence; no runtime code generation."""
import base64,hashlib,importlib.metadata as md,json,pathlib,platform,struct,sys
from collections import deque
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name
from layout import R,ROOT,C
def sha(b):return hashlib.sha256(b).hexdigest()
def elf(b):
 if len(b)<64 or b[:7]!=b'\x7fELF\x02\x01\x01':raise ValueError('not ELF64 LE')
 _,kind,arch,ver,entry,ph,sh,flags,hs,ps,num,*_=struct.unpack_from('<16sHHIQQQIHHHHHH',b)
 assert (kind,arch,ver,hs,ps)==(2,62,1,64,56) and 1<=num<=128 and ph+num*56<=len(b)
 p=[struct.unpack_from('<IIQQQQQQ',b,ph+i*56) for i in range(num)]
 loads=[q for q in p if q[0]==1];stack=[q for q in p if q[0]==0x6474e551]
 assert loads and len(stack)==1 and stack[0][1]==6 and not any(q[0] in (2,3) for q in p)
 for typ,flags,off,va,pa,fs,ms,align in loads:
  assert flags in (4,5,6) and fs<=ms and off+fs<=len(b) and align==4096 and (va-off)%align==0
 assert any(q[1]&1 and q[3]<=entry<q[3]+q[5] for q in loads)
 return dict(format='ELF64-x86_64-ET_EXEC',load_flags=[q[1] for q in loads],gnu_stack_flags=stack[0][1],dynamic=False,interpreter=False,writable_executable=False)
def package_closure():
 q=deque([('mcp','')]);seen=set();packages={};edges=set()
 while q:
  name,extra=q.popleft();name=canonicalize_name(name)
  if (name,extra) in seen:continue
  seen.add((name,extra));d=md.distribution(name);meta=d.metadata
  if name not in packages:
   fs=d.files or [];licenses=[];hashcount=unhashed=total=0;issues=[]
   for f in sorted(fs,key=str):
    # Record integrity is local observation only, not a trusted wheel signature.
    loc=d.locate_file(f)
    if f.hash:
     try:
      b=loc.read_bytes();actual=base64.urlsafe_b64encode(hashlib.new(f.hash.mode,b).digest()).rstrip(b'=').decode()
      if actual!=f.hash.value or (f.size is not None and len(b)!=f.size):issues.append(str(f))
      hashcount+=1;total+=len(b)
     except (OSError,ValueError):issues.append(str(f))
    else:unhashed+=1
    path=str(f)
    if '.dist-info/' in path and (path.split('/')[-1].lower().startswith(('license','copying','notice')) or '/licenses/' in path):
     if loc.is_file():
      b=loc.read_bytes();licenses.append(dict(path=path,sha256=sha(b),bytes=len(b)))
   packages[name]=dict(name=name,version=d.version,license_expression=meta.get('License-Expression'),license_declared=meta.get('License'),license_classifiers=sorted(x for x in meta.get_all('Classifier',[]) if x.startswith('License ::')),license_files=licenses,record_hashed_files=hashcount,record_hashed_bytes=total,record_unhashed_entries=unhashed,record_issues=issues,extras=[])
  if extra:packages[name]['extras'].append(extra)
  for spec in d.requires or []:
   r=Requirement(spec)
   if r.marker and not r.marker.evaluate({'extra':extra}):continue
   child=canonicalize_name(r.name);v=md.version(child)
   assert r.specifier.contains(v,prereleases=True),(name,spec,v)
   edges.add((name,extra,child,str(r.specifier),','.join(sorted(r.extras))))
   q.append((child,''));q.extend((child,e) for e in sorted(r.extras))
 assert packages['mcp']['version']=='1.29.0'
 return [packages[n] for n in sorted(packages)],[dict(source=a,extra=b,target=c,constraint=d,target_extras=e) for a,b,c,d,e in sorted(edges)]
def produce(out):
 out.mkdir(parents=True,exist_ok=True)
 comp,plain,dirs,files=C.bundle();v=C.load('r28a/verify_release.py','_v');f,ds,m=v.check_archive(comp,C.CHASH)
 native=[]
 for e in m['files']:
  if e['group']=='native':
   b=f[e['path']][0];native.append(dict(path=e['path'],bytes=len(b),sha256=sha(b),scope='R28-A distribution',license=e['license'],elf=elf(b)))
 for path in ('r28b/dbes-deploy','r28b/dbes-recovery','r28c/dbes-activate','r28d/dbes-host-gate'):
  b=(ROOT/path).read_bytes();native.append(dict(path=path,bytes=len(b),sha256=sha(b),scope='separate lifecycle/host gateway',license='Apache-2.0',elf=elf(b)))
 packages,edges=package_closure()
 payload=[dict(path=p,size=len(b),sha256=sha(b),mode=mode) for p,(b,mode) in sorted(f.items())]
 overlay=[dict(path=p,bytes=(R/p).stat().st_size,sha256=sha((R/p).read_bytes()),license='Apache-2.0') for p in ('author.py','server.py','host_gate.py','transport.py','legacy_contract.py')]
 data=dict(format='PZ-DEPENDENCY-INVENTORY/1',archive_sha256=C.CHASH,archive_files=payload,native=native,optional_host_overlay=overlay,python_profile=dict(implementation=platform.python_implementation(),version=platform.python_version(),platform=sys.platform,architecture=platform.machine()),mcp_packages=packages,mcp_dependency_edges=edges,external_requirements=['Linux x86-64 kernel; 4 KiB page profile; SSE4.2 for storage','executable memfd seals, close_range, execveat, pidfd/timerfd, flock, renameat2, fsync','Python stdlib and /proc/self/fd for optional hardened host gate invocation','MCP SDK and transitive dependencies only for optional MCP stdio','X11 server and font for GUI; Xorg dummy/XTest for laboratory GUI tests','Python packaging module for external audit only; GNU tools/namespace/chroot for external verification'],limits=['Installed distribution metadata/RECORD self-consistency, not independent wheel hashes or vulnerability scan','License metadata not legal certification; no third-party packages redistributed','Physical Ubuntu 26.04, Wayland/accessibility, hosted providers, actual signing authority and OS not validated'])
 (out/'inventory.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n')
 (out/'optional-mcp-observed-versions.txt').write_text('# Observed Linux Python '+platform.python_version()+' closure; version pins only, not trusted wheel hash lock.\n'+''.join(f"{p['name']}=={p['version']}\n" for p in packages))
 print('Native ELFs',len(native),'bytes',sum(n['bytes'] for n in native),'MCP packages',len(packages),'edges',len(edges),'RECORD hashed files',sum(p['record_hashed_files'] for p in packages),'issues',sum(len(p['record_issues']) for p in packages),'license file refs',sum(len(p['license_files']) for p in packages))
 for p in packages:
  if p['record_issues'] or not p['license_files']:print(p['name'],'issues',len(p['record_issues']),'license files',len(p['license_files']))
 assert len(native)==22 and len(payload)==89
 return sum(len(p['record_issues']) for p in packages)
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('out',nargs='?',type=pathlib.Path,default=R/'run');p.add_argument('--require-clean',action='store_true');a=p.parse_args();n=produce(a.out);sys.exit(2 if a.require_clean and n else 0)
