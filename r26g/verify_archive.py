"""External, digest-pinned SDK archive validation and fresh-directory extraction.

Never executes included code. Caller supplies both independently trusted
digests and an exclusively controlled parent directory.
"""
import argparse,gzip,hashlib,io,json,re,shutil,tarfile,zlib
from pathlib import Path,PurePosixPath
CAP=4*1024*1024

def require(condition,message):
    if not condition:raise ValueError(message)
def sha(b):return hashlib.sha256(b).hexdigest()
def validate(raw,archive_pin,manifest_pin):
    require(isinstance(archive_pin,str) and re.fullmatch('[a-f0-9]{64}',archive_pin),'archive pin')
    require(isinstance(manifest_pin,str) and re.fullmatch('[a-f0-9]{64}',manifest_pin),'manifest pin')
    require(len(raw)<=CAP and sha(raw)==archive_pin,'archive size/digest')
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:
        tar=g.read(CAP+1)
    require(len(tar)<=CAP,'expanded cap')
    files={};last=''
    with tarfile.open(fileobj=io.BytesIO(tar),mode='r:') as t:
        for m in t:
            p=PurePosixPath(m.name)
            require(len(files)<128 and m.name>last and not p.is_absolute() and p.as_posix()==m.name and m.name!='.' and '..' not in p.parts and '.' not in p.parts and re.fullmatch(r'[A-Za-z0-9._/-]{1,100}',m.name),'unsafe or duplicate path')
            require(m.isfile() and m.type==tarfile.REGTYPE and not m.pax_headers and m.mode in (0o644,0o755) and m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and 0<=m.size<=CAP,'unsafe member metadata')
            body=t.extractfile(m).read();require(len(body)==m.size,'member size')
            files[m.name]=(body,m.mode);last=m.name
    # Canonical USTAR exact bytes, including end padding; reject ignored
    # trailing records or alternate extension headers.
    expected=io.BytesIO()
    with tarfile.open(fileobj=expected,mode='w',format=tarfile.USTAR_FORMAT) as t:
        for name,(b,mode) in files.items():
            m=tarfile.TarInfo(name);m.size=len(b);m.mode=mode;t.addfile(m,io.BytesIO(b))
    require(expected.getvalue()==tar,'noncanonical tar')
    require('manifest.json' in files and files['manifest.json'][1]==0o644,'missing manifest')
    mb=files['manifest.json'][0];require(sha(mb)==manifest_pin,'manifest digest')
    manifest=json.loads(mb)
    require(manifest['format']=='PZSDK-KIT-1' and manifest['version']=='1.1.0-lab.1' and manifest['target']=='Linux x86-64 SysV 4 KiB' and manifest['status']=='bounded-lab-only','manifest identity')
    names=set()
    for e in manifest['files']:
        n=e['path'];require(n not in names and n in files and n!='manifest.json','manifest inventory')
        b,mode=files[n];require((len(b),mode,sha(b))==(e['size'],e['mode'],e['sha256']),'member content/mode')
        names.add(n)
    require(names|{'manifest.json'}==set(files),'unexpected file')
    for n in files:
        require(not any(str(q) in files for q in PurePosixPath(n).parents if str(q)!='.'),'file directory collision')
    return files,manifest

def extract(raw,archive_pin,manifest_pin,out):
    files,manifest=validate(raw,archive_pin,manifest_pin)
    out=Path(out);out.mkdir(mode=0o700,parents=False,exist_ok=False)
    try:
        for name,(b,mode) in files.items():
            p=out/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(b)
            p.chmod(mode)
    except BaseException:
        shutil.rmtree(out);raise
    return manifest

def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('--archive-sha',required=True);p.add_argument('--manifest-sha',required=True);p.add_argument('--out',type=Path);a=p.parse_args()
    try:
        with a.archive.open('rb') as f:raw=f.read(CAP+1)
        manifest=extract(raw,a.archive_sha,a.manifest_sha,a.out) if a.out else validate(raw,a.archive_sha,a.manifest_sha)[1]
    except (OSError,ValueError,KeyError,TypeError,tarfile.TarError,EOFError,zlib.error) as e:p.exit(1,f'refused: {e}\n')
    print('verified',manifest['version'],len(manifest['files'])+1,'files; no execution')
if __name__=='__main__':main()
