"""External deterministic packing of frozen administrative and payload bytes."""
import argparse,gzip,io,json,tarfile
from pathlib import Path,PurePosixPath
from verify_package import *
R=Path(__file__).resolve().parent;ROOT=R.parent
SRC={
 'native/dbes-deploy-rc2':'r28e/dbes-deploy-rc2',
 'native/dbes-deploy':'r28g/dbes-deploy',
 'native/dbes-recovery':'r28g/dbes-recovery',
 'native/dbes-transition-11':'r28h/dbes-transition-11',
 'author/dbes-author-lease':'r28j/dbes-author-lease',
 **{'author/'+n:'r28j/'+n for n in ('author.py','server.py','host_gate.py','transport.py')},
 **{n:('r28e/dist/' if '1.0.0-rc.2' in n else 'r28f/dist/')+n.split('/')[-1] for n in PAYLOADS},
 'docs/R28-G-ABI.md':'r28g/ABI.md','docs/R28-H-ABI.md':'r28h/ABI.md','docs/R28-H-DEPENDENCIES.md':'r28h/DEPENDENCIES.md','docs/R28-J-ABI.md':'r28j/ABI.md','docs/R28-J-DEPENDENCIES.md':'r28j/DEPENDENCIES.md',
}
def build(out):
 pins=json.loads((R/'SOURCE-PINS.json').read_text());assert set(pins)==set(SRC.values())
 files={};dirs={};entries=[]
 def add(n,b,origin):
  assert n in EXPECTED and n not in files
  mode=0o755 if n in NATIVE else 0o644
  kind='native-elf' if n in NATIVE else 'optional-host-python' if n in HOST else 'frozen-payload' if n in PAYLOADS else 'documentation'
  files[n]=(b,mode)
  for p in PurePosixPath(n).parents:
   if str(p)!='.':dirs[str(p)]=0o700
  entries.append(dict(path=n,size=len(b),mode=mode,sha256=sha(b),kind=kind,source=origin))
 for n,src in sorted(SRC.items()):
  b=(ROOT/src).read_bytes();assert sha(b)==pins[src],src;add(n,b,src)
 current=next(n for n in PAYLOADS if '1.1.0' in n)
 with tarfile.open(fileobj=io.BytesIO(files[current][0]),mode='r:gz') as t:
  for n in ('LICENSE','NOTICE'):add(n,t.extractfile(n).read(),SRC[current]+'!'+n)
 add('README.md',(R/'PACKAGE.md').read_bytes(),'r28k/PACKAGE.md')
 add('author/requirements.txt',b'mcp==1.29.0\n','r28k optional host tested dependency')
 assert set(files)==EXPECTED
 m=dict(format='PZDBES-CONTROL-1',version=VERSION,status='digest-pinned-public-lab-only',target='Linux x86-64 SysV 4 KiB',root_mode=0o700,lab_root_public=ROOT_PUB,payloads=PINS,source_commit='1dbe68c4f772d7628fa708473d378a6a2d29b5b9',directories=[dict(path=n,mode=v) for n,v in sorted(dirs.items())],files=sorted(entries,key=lambda e:e['path']))
 mb=dump(m);files['MANIFEST.json']=(mb,0o644);plain=tar_bytes(files,dirs);z=io.BytesIO()
 with gzip.GzipFile(filename='',mode='wb',fileobj=z,mtime=0,compresslevel=9) as g:g.write(plain)
 raw=z.getvalue();validate(raw,sha(raw),sha(mb))
 out.mkdir(parents=True,exist_ok=True)
 (out/ARCHIVE).write_bytes(raw);(out/'MANIFEST.json').write_bytes(mb)
 metadata=dict(archive=ARCHIVE,archive_bytes=len(raw),archive_sha256=sha(raw),expanded_bytes=len(plain),expanded_sha256=sha(plain),manifest_sha256=sha(mb),file_count=len(files),directory_count=len(dirs)+1,installed_file_bytes=sum(len(b) for b,_ in files.values()),native_elf_count=len(NATIVE),native_elf_bytes=sum(len(files[n][0]) for n in NATIVE),payload_archive_bytes=sum(len(files[n][0]) for n in PAYLOADS),optional_host_python_bytes=sum(len(files[n][0]) for n in HOST))
 (out/'release.json').write_bytes(dump(metadata))
 (out/'SHA256SUMS').write_text(sha(raw)+'  '+ARCHIVE+'\n'+sha(mb)+'  MANIFEST.json\n'+sha(dump(metadata))+'  release.json\n')
 print(json.dumps(metadata,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.out)
