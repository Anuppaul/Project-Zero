"""Independent external canonical TAR policy oracle; no native table/layout imports."""
import hashlib,io,json,pathlib,tarfile,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent
RAW=(ROOT/'r23a/profile.json').read_bytes()
assert hashlib.sha256(RAW).hexdigest()=='313dacff9b778306ff370ef6486474259fa740344f9811c6067912193816288f'
EXPECTED={e['path']:e for e in json.loads(RAW)['entries']}
EXPECTED['profile.json']=dict(size=len(RAW),mode=0o644,sha256=hashlib.sha256(RAW).hexdigest())
SIZE=194560
def verify(data):
 if len(data)!=SIZE:return None
 try:
  out=io.BytesIO();idx=['path\toffset\tsize\tmode\n'];seen=set()
  with tarfile.open(fileobj=io.BytesIO(data),mode='r:') as source,tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as rebuilt:
   for entry in source:
    if entry.name not in EXPECTED or entry.name in seen:return None
    e=EXPECTED[entry.name]
    if (entry.type,entry.size,entry.mode,entry.uid,entry.gid,entry.mtime,entry.uname,entry.gname,entry.linkname)!=(tarfile.REGTYPE,e['size'],e['mode'],0,0,0,'','',''):return None
    payload=source.extractfile(entry).read()
    if len(payload)!=e['size'] or hashlib.sha256(payload).hexdigest()!=e['sha256']:return None
    if entry.name=='profile.json' and payload!=RAW:return None
    if seen and entry.name<=prev:return None
    prev=entry.name;seen.add(entry.name)
    m=tarfile.TarInfo(entry.name);m.size=e['size'];m.mode=e['mode']
    idx.append(f'{m.name}\t{entry.offset_data}\t{m.size}\t{m.mode:04o}\n')
    rebuilt.addfile(m,io.BytesIO(payload))
  if seen!=EXPECTED.keys() or out.getvalue()!=data:return None
  return ''.join(idx).encode()
 except (tarfile.TarError,ValueError,OverflowError,EOFError,OSError):return None
if __name__=='__main__':
 data=sys.stdin.buffer.read(SIZE+1);out=verify(data)
 if out is None:sys.exit(1)
 sys.stdout.buffer.write(out)
