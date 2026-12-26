"""Independent package and Native ELF/hex checks; no execution."""
import gzip,io,json,pathlib,struct,sys,tarfile
from verify_package import *
from catalog import R,ROOT,CHASH,MHASH,DHASH,bundle
from pack import SRC
import csv
ROWS=[]
def check(n,ok):assert ok,n;ROWS.append((n,'PASS'))
def refuse(n,fn):
 try:fn()
 except (ValueError,KeyError,TypeError,EOFError,OSError,tarfile.TarError):check(n,True)
 else:raise AssertionError(n)
def main(path):
 raw,plain,_,_=bundle();f,d,m,_=validate(raw,CHASH,MHASH)
 check('exact-archive-manifest-expanded',sha(plain)==DHASH and len(f)==21 and len(d)==4)
 pins=json.loads((R/'SOURCE-PINS.json').read_text())
 for n,src in sorted(SRC.items()):
  b=(ROOT/src).read_bytes();check('frozen-source-'+n,sha(b)==pins[src] and f[n][0]==b)
 check('no-bootstrap-in-package',not any('dbes-control-deploy' in n or 'dbes-control-recovery' in n for n in f))
 check('no-lab-signer-in-package',not any('oracle' in n or 'seed' in n or 'probe' in n for n in f))
 from hashlib import sha256
 secrets=[b'Project Zero R28-H PUBLIC LAB ROOT ONLY',*[b'Project Zero R28-H PUBLIC LAB RELEASE '+k+b' ONLY' for k in (b'A',b'B',b'C')]]
 for n in sorted(NATIVE):
  b=f[n][0];check('no-private-lab-seed-'+n,all(s not in b and sha256(s).digest() not in b for s in secrets))
 check('public-lab-root-in-authority-binaries',bytes.fromhex(ROOT_PUB) in f['native/dbes-transition-11'][0] and bytes.fromhex(ROOT_PUB) in f['author/dbes-author-lease'][0])
 refuse('wrong-archive-pin',lambda:validate(raw,'0'*64,MHASH))
 refuse('wrong-manifest-pin',lambda:validate(raw,CHASH,'0'*64))
 refuse('truncated',lambda:validate(raw[:-1],CHASH,MHASH))
 def mutate(n,files,dirs=d,manifest_pin=MHASH):
  z=gzip.compress(tar_bytes(files,dirs),mtime=0);refuse(n,lambda:validate(z,sha(z),manifest_pin))
 a=f.copy();a['README.md']=(a['README.md'][0]+b'x',0o644);mutate('repinned-altered-member',a)
 a=f.copy();del a['README.md'];mutate('repinned-missing-member',a)
 for n in ('extra','../escape','/escape','docs/../escape','docs//extra'):
  a=f.copy();a[n]=(b'x',0o644);mutate('repinned-unsafe-member-'+n,a)
 dirs=d.copy();dirs['author']=0o755;mutate('repinned-directory-mode',f,dirs)
 a=f.copy();a['author/dbes-author-lease']=(a['author/dbes-author-lease'][0],0o644);mutate('repinned-native-mode',a)
 a=f.copy();p=sorted(PAYLOADS)[0];b,mode=a[p];a[p]=(b[:-1]+bytes([b[-1]^1]),mode)
 m2=json.loads(f['MANIFEST.json'][0]);next(e for e in m2['files'] if e['path']==p)['sha256']=sha(a[p][0]);mb=dump(m2);a['MANIFEST.json']=(mb,0o644)
 mutate('repinned-and-resealed-payload-refused',a,manifest_pin=sha(mb))
 # TAR type, duplicate and altered metadata independent of the fixed pin.
 for n,typ in [('symlink',tarfile.SYMTYPE),('hardlink',tarfile.LNKTYPE),('fifo',tarfile.FIFOTYPE)]:
  out=io.BytesIO()
  with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
   for name,mode in sorted(d.items()):
    ti=tarfile.TarInfo(name);ti.type=tarfile.DIRTYPE;ti.mode=mode;t.addfile(ti)
   for name,(b,mode) in sorted(f.items()):
    ti=tarfile.TarInfo(name);ti.mode=mode
    if name=='README.md':ti.type=typ;ti.linkname='other' if typ!=tarfile.FIFOTYPE else '';t.addfile(ti)
    else:ti.size=len(b);t.addfile(ti,io.BytesIO(b))
  z=gzip.compress(out.getvalue(),mtime=0);refuse('repinned-type-'+n,lambda:validate(z,sha(z),MHASH))
 for name,size,digest in [('dbes-control-deploy',27399,'5620494b1c7a1e5f747cb6c8eb14eb520ff1dce20a93dcad3038f5bbf0360ea4'),('dbes-control-recovery',9909,'c9125df00092b2c3c1ad911b76d723de5e1636082b197a84c512ba15219eaabc')]:
  b=(R/name).read_bytes();check(name+'-identity',len(b)==size and sha(b)==digest and bytes.fromhex((R/(name+'.hex')).read_text())==b)
  check(name+'-elf-header',b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(2,62))
  ph=[struct.unpack_from('<IIQQQQQQ',b,64+56*i) for i in range(struct.unpack_from('<H',b,56)[0])]
  check(name+'-static-rx-nx-stack',[(p[0],p[1]) for p in ph]==[(1,5),(0x6474e551,6)])
 with path.open('w',newline='') as out:
  w=csv.writer(out,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'independent package case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
