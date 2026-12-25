"""External release archive/tree verification; does not extract or execute anything."""
import argparse,gzip,hashlib,io,json,os,re,stat,sys,zlib
from pathlib import Path
NAME='project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64'
PARENT='c21b977b4d68d9890f7bb613758352b9e10bdb5b'
MAX_ARCHIVE=2*1024*1024;MAX_TAR=8*1024*1024
class Invalid(ValueError):pass
def require(v,msg):
 if not v:raise Invalid(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def safe(path):
 return bool(path) and len(path)<=240 and all(re.fullmatch('[A-Za-z0-9._-]+',x) and x not in ('.','..') for x in path.split('/'))
def ascii_field(b):
 p,_,tail=b.partition(b'\0')
 require(not any(tail),'nonzero string padding')
 try:return p.decode('ascii')
 except UnicodeError:raise Invalid('non-ASCII header') from None
def octal(b):
 v=b.rstrip(b'\0 ').lstrip(b' ')
 require(v and re.fullmatch(b'[0-7]+',v) is not None,'noncanonical numeric field')
 return int(v,8)
def parse_raw(raw):
 require(len(raw)%10240==0,'invalid USTAR record size')
 pos=0;seen=set();files={};directories={};order=[]
 while pos+512<=len(raw):
  h=raw[pos:pos+512]
  if not any(h):break
  require(h[257:265]==b'ustar\0' + b'00','not canonical USTAR')
  require(octal(h[148:156])==sum(h[:148])+8*32+sum(h[156:]),'header checksum')
  require(not any(h[157:257]) and not any(h[265:329]),'link or owner names present')
  require(octal(h[108:116])==octal(h[116:124])==octal(h[136:148])==0,'non-normalized uid/gid/time')
  name=ascii_field(h[:100]);prefix=ascii_field(h[345:500]);path=(prefix+'/' if prefix else '')+name
  typ=h[156:157];size=octal(h[124:136]);mode=octal(h[100:108]);path=path.removesuffix('/') if typ==b'5' else path
  require(safe(path) and (path==NAME or path.startswith(NAME+'/')),'unsafe or foreign path')
  require(path not in seen,'duplicate path');seen.add(path);order.append(path)
  require(typ in (b'0',b'5'),'nonregular member type')
  require(size<=MAX_TAR,'member too large')
  end=pos+512+((size+511)//512)*512;require(end<=len(raw),'truncated member')
  body=raw[pos+512:pos+512+size];require(not any(raw[pos+512+size:end]),'nonzero member padding')
  if typ==b'5':
   require(size==0 and mode==(0o700 if path==NAME else 0o755),'directory size/mode')
   directories[path]=mode
  else:
   require(path!=NAME and mode in (0o644,0o755),'file mode/root')
   files[path[len(NAME)+1:]]=(body,mode)
  pos=end;require(len(seen)<=512,'member count bound')
 require(len(raw)>=pos+1024 and not any(raw[pos:]) and len(raw)==((pos+1024+10239)//10240)*10240,'invalid tar terminator/trailing data')
 expected_dirs={NAME}
 for p in files:
  expected_dirs.update(str(d) for d in (Path(NAME)/p).parents if str(d)!='.')
 require(set(directories)==expected_dirs,'missing/extra directory')
 require(order==sorted(directories)+[NAME+'/'+x for x in sorted(files)],'member order')
 return files,directories
def pairs(items):
 d={}
 for k,v in items:
  require(k not in d,'duplicate JSON field');d[k]=v
 return d
def check_manifest(files):
 require('MANIFEST.json' in files and 'SHA256SUMS' in files,'missing manifest/checksums')
 require(files['MANIFEST.json'][1]==files['SHA256SUMS'][1]==0o644,'index mode')
 try:m=json.loads(files['MANIFEST.json'][0],object_pairs_hook=pairs)
 except (UnicodeError,json.JSONDecodeError,RecursionError) as e:raise Invalid('invalid manifest') from e
 require(type(m) is dict and m.get('format')=='PZ-DIST/1' and m.get('name')==NAME and m.get('parent_commit')==PARENT and m.get('version')=='1.0.0-rc.1-lab','unexpected release identity')
 entries=m.get('files');require(type(entries) is list and len(entries)<=510,'manifest entries')
 seen=[];totals={}
 for e in entries:
  require(type(e) is dict and set(e)=={'path','size','sha256','mode','group','origin','license'},'manifest record schema')
  path=e['path'];require(type(path) is str and safe(path) and path not in ('MANIFEST.json','SHA256SUMS') and path in files,'missing manifest file')
  require(path not in seen,'duplicate manifest path');seen.append(path)
  b,mode=files[path];require(type(e['size']) is int and type(e['mode']) is int and (len(b),mode,sha(b))==(e['size'],e['mode'],e['sha256']),'manifest file identity/mode mismatch')
  group=e['group'];require(type(group) is str and group in ('native','host','documentation','license','authoring-data','raw-sdk'),'manifest group')
  tot=totals.setdefault(group,{'files':0,'bytes':0});tot['files']+=1;tot['bytes']+=len(b)
  require(type(e['origin']) is dict and type(e['license']) is str and bool(e['license']),'provenance/license fields')
  if group=='native':require(mode==0o755 and b[:4]==b'\x7fELF','native file metadata')
  else:require(mode==0o644,'non-native execute mode')
 require(seen==sorted(seen) and set(seen)==set(files)-{'MANIFEST.json','SHA256SUMS'},'manifest set/order mismatch')
 require(m.get('totals')==totals,'manifest totals mismatch')
 check=''.join(f'{sha(b)}  {p}\n' for p,(b,_) in sorted(files.items()) if p!='SHA256SUMS').encode()
 require(files['SHA256SUMS'][0]==check,'installed checksum index mismatch')
 return m
def check_archive(data,expected):
 require(type(expected) is str and re.fullmatch('[0-9a-f]{64}',expected) is not None,'invalid independent digest')
 require(len(data)<=MAX_ARCHIVE and sha(data)==expected,'archive digest/size mismatch')
 try:
  with gzip.GzipFile(fileobj=io.BytesIO(data)) as g:raw=g.read(MAX_TAR+1)
 except (OSError,EOFError,zlib.error) as e:raise Invalid('invalid gzip') from e
 require(len(raw)<=MAX_TAR,'expanded size bound')
 files,ds=parse_raw(raw);manifest=check_manifest(files)
 return files,ds,manifest
def check_tree(root,files,ds):
 root=Path(root)
 expected_dirs={Path(x).relative_to(NAME).as_posix():mode for x,mode in ds.items()}
 require(root.is_dir() and not root.is_symlink(),'installed root absent/symlink')
 seen=set();seen_dirs=set()
 for current,dirs,leaves in os.walk(root,followlinks=False):
  p=Path(current);key=p.relative_to(root).as_posix();s=p.lstat()
  require(key in expected_dirs and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==expected_dirs[key] and s.st_uid==os.getuid(),'directory identity/mode')
  seen_dirs.add(key)
  for n in dirs:
   q=p/n;require(not q.is_symlink(),'directory symlink')
  for n in leaves:
   q=p/n;key=q.relative_to(root).as_posix();s=q.lstat()
   require(key in files and stat.S_ISREG(s.st_mode) and s.st_uid==os.getuid(),'unknown/nonregular installed file')
   b,mode=files[key];require(stat.S_IMODE(s.st_mode)==mode and s.st_size==len(b) and q.read_bytes()==b,'installed file identity/mode')
   seen.add(key)
 require(seen==set(files) and seen_dirs==set(expected_dirs),'missing installed entries')
def main():
 p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--sha256',required=True);p.add_argument('--installed',type=Path);a=p.parse_args()
 try:
  with a.archive.open('rb') as f:data=f.read(MAX_ARCHIVE+1)
  files,ds,m=check_archive(data,a.sha256)
  if a.installed:check_tree(a.installed,files,ds)
  print('VERIFIED',m['name'],len(files),'files',sum(len(b) for b,_ in files.values()),'installed bytes')
 except (Invalid,OSError) as e:print('REFUSED:',e,file=sys.stderr);return 1
 return 0
if __name__=='__main__':sys.exit(main())
