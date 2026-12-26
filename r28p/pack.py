"""External reproducible packing of exact source-pinned host-launch kit."""
from verify_package import *
def build(out):
 expected=pins();files={}
 for n in SOURCES:
  b=source_bytes(n);need(sha(b)==expected[n],'source pin '+n);files[n]=(b,mode(n))
 mb=dump(manifest(files));files['MANIFEST.json']=(mb,0o644)
 plain=tar_bytes(files,DIRS);raw=compress(plain)
 validate(raw,sha(raw),sha(mb))
 out.mkdir(parents=True,exist_ok=True)
 (out/ARCHIVE).write_bytes(raw);(out/'MANIFEST.json').write_bytes(mb)
 release=dict(archive=ARCHIVE,archive_bytes=len(raw),archive_sha256=sha(raw),expanded_bytes=len(plain),expanded_sha256=sha(plain),
  manifest_sha256=sha(mb),file_count=len(files),directory_count=len(DIRS)+1,installed_file_bytes=sum(len(b) for b,_ in files.values()),
  native_elf_count=1,native_elf_bytes=len(files[EXE][0]),optional_host_python_bytes=sum(len(b) for n,(b,_) in files.items() if n.endswith('.py')),compatibility=COMPAT)
 rb=dump(release);(out/'release.json').write_bytes(rb)
 (out/'SHA256SUMS').write_text(sha(raw)+'  '+ARCHIVE+'\n'+sha(mb)+'  MANIFEST.json\n'+sha(rb)+'  release.json\n')
 print(json.dumps(release,indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=pathlib.Path,required=True);a=p.parse_args();build(a.out)
