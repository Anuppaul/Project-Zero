"""External deterministic candidate packaging; copies machine bytes unchanged."""
import argparse,gzip,io,json,sys,tarfile
from pathlib import Path,PurePosixPath
from verify_release import ARCHIVE,VERSION,sha,dump,tar_bytes,validate
R=Path(__file__).resolve().parent;ROOT=R.parent
RC2='r28e/dist/project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64.tar.gz'
SDK='r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz'
SDK_MANIFEST='181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035'
RC2_ROOT='project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64'
RC2_EXPANDED='eded7401ba5a3904c5de6caf9af4c70049651afa5381db9bd3025c9552ca9312'
def build(out):
 source_pins=json.loads((R/'SOURCE-PINS.json').read_text());pins=source_pins['sha256']
 used=set()
 def source(n):
  b=(ROOT/n).read_bytes();assert sha(b)==pins[n],n;used.add(n);return b
 files={};dirs={};items=[]
 def dir(n,m=0o700):
  assert n not in files
  if n in dirs:assert dirs[n]==m
  else:dirs[n]=m
 def add(n,b,m,origin):
  assert n not in files and n not in dirs
  for p in PurePosixPath(n).parents:
   if str(p)!='.' and str(p) not in dirs:dir(str(p))
  files[n]=(b,m);items.append(dict(path=n,size=len(b),mode=m,sha256=sha(b),source=origin,kind='native-elf' if b.startswith(b'\x7fELF') and m==0o755 else 'host-python' if n.endswith('.py') else 'data-or-documentation'))
 raw=source(RC2);plain=gzip.decompress(raw);assert len(plain)==604160 and sha(plain)==RC2_EXPANDED
 with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
  for m in t:
   assert m.name==RC2_ROOT or m.name.startswith(RC2_ROOT+'/')
   n='legacy-rc2'+m.name[len(RC2_ROOT):]
   if m.isdir():dir(n,m.mode)
   else:assert m.isfile();add(n,t.extractfile(m).read(),m.mode,RC2+'!'+m.name)
 assert len(files)==91 and len(dirs)==29 and sha(files['legacy-rc2/MANIFEST.json'][0])=='a9ecfb7e836389a8f200d140a7048e9c4492622dbc7236dbf97462a207d03c9a'
 import importlib.util
 spec=importlib.util.spec_from_file_location('sdk_verify',ROOT/'r26g/verify_archive.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 sdk,sm=mod.validate(source(SDK),pins[SDK],SDK_MANIFEST)
 for n,(b,m) in sdk.items():add('sdk/'+n,b,m,SDK+'!'+n)
 for n in ('LICENSE','NOTICE'):add(n,sdk[n][0],0o644,SDK+'!'+n)
 for n in ('author.py','server.py','host_gate.py','transport.py','dbes-host-gate','SECURITY.md'):
  p='r27b/'+n;add('host/'+n,source(p),0o755 if n=='dbes-host-gate' else 0o644,p)
 add('host/requirements.txt',files['legacy-rc2/host/requirements.txt'][0],0o644,RC2+'!'+RC2_ROOT+'/host/requirements.txt')
 add('apps/csv-profile',source('r24e/fixtures/csv-profile-v2'),0o755,'r24e/fixtures/csv-profile-v2')
 for n in ('csv-profile-v1','csv-profile-v1.pzs','csv-profile-v2.pzs','forward.pzp','reverse.pzp'):
  p='r24e/fixtures/'+n;add('authoring/'+n,source(p),0o644,p)
 for name in ('PLAN.md','README.md'):add('docs/csv-'+name,source('r24e/'+name),0o644,'r24e/'+name)
 add('README.md',(R/'PACKAGE.md').read_bytes(),0o644,'r28f/PACKAGE.md')
 assert used==set(pins)
 manifest=dict(format='PZDBES-CANDIDATE-1',version=VERSION,status='unsigned-lab-only',target='Linux x86-64 SysV 4 KiB',parent=source_pins['parent'],root_mode=0o700,legacy_archive_sha256=pins[RC2],sdk_archive_sha256=pins[SDK],sdk_manifest_sha256=SDK_MANIFEST,canonical_catalog_sha256=sm['canonical_sha256'],directories=[dict(path=n,mode=m) for n,m in sorted(dirs.items())],files=sorted(items,key=lambda e:e['path']))
 mb=dump(manifest);files['MANIFEST.json']=(mb,0o644)
 plain=tar_bytes(files,dirs);z=io.BytesIO()
 with gzip.GzipFile(filename='',mode='wb',fileobj=z,mtime=0,compresslevel=9) as g:g.write(plain)
 archive=z.getvalue();validate(archive,sha(archive),sha(mb))
 out.mkdir(parents=True,exist_ok=True);(out/ARCHIVE).write_bytes(archive);(out/'MANIFEST.json').write_bytes(mb)
 (out/'SHA256SUMS').write_text(sha(archive)+'  '+ARCHIVE+'\n'+sha(mb)+'  MANIFEST.json\n')
 meta=dict(archive=ARCHIVE,archive_bytes=len(archive),archive_sha256=sha(archive),expanded_bytes=len(plain),expanded_sha256=sha(plain),manifest_sha256=sha(mb),file_count=len(files),directory_count=len(dirs)+1,installed_file_bytes=sum(len(b) for b,m in files.values()),native_elf_count=sum(e['kind']=='native-elf' for e in items),native_elf_bytes=sum(e['size'] for e in items if e['kind']=='native-elf'),optional_host_python_bytes=sum(e['size'] for e in items if e['kind']=='host-python'),legacy_file_bytes=sum(len(b) for n,(b,m) in files.items() if n.startswith('legacy-rc2/')),sdk_file_bytes=sum(len(b) for n,(b,m) in files.items() if n.startswith('sdk/')))
 (out/'release.json').write_bytes(dump(meta));print(json.dumps(meta,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.out)
