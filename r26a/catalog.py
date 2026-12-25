"""External inventory and catalog packing; not SDK runtime."""
import json,tarfile,hashlib,struct
from pathlib import Path
R=Path(__file__).resolve().parent
ARCHIVE=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
PINS={'lib/sha256.bin':'e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000','lib/resolver.bin':'cf5522427d99ffc22d1032fed745385b69951d32e5e65da3a01ff9b6cad5a76e','lib/loader.bin':'335c9095eaf4de91793ce945f6c69dde9decab779fbd03e873972d4f0609d02e','lib/network-sdk-v1.0.bin':'a6c3d2b09f394f52b06ba9b422c570506c627a3c4a6f06b2e84a8fb6da85d290','lib/network-sdk-v1.1.bin':'f05bb7c70dd09cab494415b4d87d36ff6ea9ff3ed3e68e3370de33ef5a862cd6'}
WRITER=bytes.fromhex('4889fe ba20000000 bf01000000 b801000000 0f05 4883f8fc 74f3 4885c0 7e0b 4801c6 4829c2 75e6 31c0 c3 b801000000 c3')
assert hashlib.sha256(WRITER).hexdigest()=='19e961146f1e71dbc13de2f83c9f35c4845c9692fcaa8fd03f606a4e8d78e11a'
def digest(b):return hashlib.sha256(b).digest()
def profile_entries():return {e['path']:e for e in json.loads((R.parent/'r23a/profile.json').read_text())['entries'] if e['path'].startswith(('bin/','lib/'))}
def archived():
 profile=profile_entries()
 with tarfile.open(ARCHIVE,'r:gz') as t:
  out={m.name:t.extractfile(m).read() for m in t.getmembers() if m.isfile() and m.name.startswith(('lib/','bin/'))}
  assert set(out)==set(profile)
  for path,b in out.items():
   e=profile[path];assert len(b)==e['size'] and digest(b).hex()==e['sha256'] and t.getmember(path).mode==e['mode']
 for p,h in PINS.items():assert digest(out[p]).hex()==h
 return out
def entries():
 b=archived()
 return [(1,1,b['lib/sha256.bin'],64,0),(2,1,WRITER,16,0),(3,1,b['lib/resolver.bin'],16,0),(4,1,b['lib/network-sdk-v1.0.bin'],4096,1),(5,1,b['lib/network-sdk-v1.1.bin'],4096,1)]
def pack(es):
 return b'PZCAT01\0'+struct.pack('<4I',1,len(es),sum(len(b) for _,_,b,_,_ in es),0)+b''.join(struct.pack('<6I',id,v,len(b),a,k,0)+digest(b) for id,v,b,a,k in es)+b''.join(b for _,_,b,_,_ in es)
def inventory():
 b=archived();e=entries();ids={1:'sha256',2:'write32',3:'resolver',4:'network-sdk-v1.0-data',5:'network-sdk-v1.1-data'}
 spec=[];profile=profile_entries()
 for path,data in sorted(b.items()):
  if path.startswith('bin/'):
   static=path.startswith('bin/store-') or path=='bin/local-exchange'
   kind='standalone native ELF';dep='Linux syscalls; storage SSE4.2 / network 4 KiB page and Unix stream' if static else 'system glibc loader/libc, libsodium.so.23, kernel ABI; authenticated lab scope'
   admit='not raw callable catalog; preserve standalone ABI'
  elif path.endswith('sha256.bin') or path.endswith('resolver.bin'):
   kind='SysV raw callable';dep='valid caller pointers, exact documented ABI; no shared libraries';admit='admitted exact pinned bytes'
  elif path.endswith('loader.bin'):
   kind='SysV raw callable';dep='trusted path, exact image pin, mmap/munmap and Linux VM contract';admit='not admitted in this catalog; path/mapping lifecycle remains separate'
  else:
   kind='versioned network image';dep='4 KiB page profile, documented export/VM contracts';admit='admitted only as R read-only data, not executable exports'
  spec.append(dict(path=path,size=len(data),sha256=digest(data).hex(),kind=kind,dependencies=dep,admission=admit,profile_abi=profile[path]['abi'],profile_dependencies=profile[path]['dependencies'],profile_source=profile[path]['source']))
 return dict(profile='R23-A lab 1.0.0 plus exact R25-E write32',source_archive=str(ARCHIVE.relative_to(R.parent)),target='Linux x86-64 4 KiB pages/SysV',artifacts=spec,initial_catalog=[dict(id=i,name=ids[i],abi_version=v,size=len(data),sha256=digest(data).hex(),alignment=a,section=['RX','R'][k]) for i,v,data,a,k in e],catalog_sha256=digest(pack(e)).hex(),extension_fixture={'id':77,'name':'add64','abi_version':1,'abi':'u64 add64(u64,u64) modulo 2^64, SysV','size':5,'sha256':digest(bytes.fromhex('488d0437 c3')).hex(),'alignment':16,'section':'RX'},abi_reference='r23a archive ABI.md and DEPENDENCIES.md; R25-E ABI.md',limitations='Bounded independently trusted catalog pin; no signature or arbitrary caller safety. Raw loader and executable network exports not admitted by initial catalog.')
if __name__=='__main__':
 (R/'fixtures/catalog.pzc').write_bytes(pack(entries()))
 (R/'inventory.json').write_text(json.dumps(inventory(),indent=2)+'\n')
