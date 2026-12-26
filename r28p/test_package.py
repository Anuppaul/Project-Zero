"""Independent external archive, compatibility, repin and ELF checks."""
import csv,io,struct,sys,tarfile
from verify_package import *
from kit_catalog import CHASH,DHASH,MHASH,N,D,bundle,MAGIC
from layout import layout
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def refuse(n,fn):
 try:fn()
 except (OSError,ValueError,KeyError,TypeError,EOFError,tarfile.TarError,zlib.error):check(n,True)
 else:raise AssertionError(n)
def main(path):
 raw,plain,_,_=bundle();f,d,m,_=validate(raw,CHASH,MHASH)
 check('exact-archive-manifest-expanded',len(raw)==N and len(plain)==D and sha(plain)==DHASH and len(f)==13 and len(d)==3)
 for n in sorted(SOURCES):
  b=source_bytes(n);check('frozen-source-'+n,f[n][0]==b and sha(b)==pins()[n])
 check('exact-control-compatibility-fields',m['compatibility']==COMPAT and m['source_commit']==SOURCE_COMMIT)
 check('no-bootstrap-or-signer-in-package',not any('launch-kit-deploy' in n or 'launch-kit-recovery' in n or 'oracle' in n or 'seed' in n or 'probe' in n for n in f))
 secrets=[b'Project Zero R28-H PUBLIC LAB ROOT ONLY',*[b'Project Zero R28-H PUBLIC LAB RELEASE '+x+b' ONLY' for x in (b'A',b'B',b'C')]]
 material=[b for b,_ in f.values()]+[(R/n).read_bytes() for n in ('dbes-host-launch-kit-deploy','dbes-host-launch-kit-recovery')]
 check('no-public-lab-private-fixture-seeds',all(secret not in b and hashlib.sha256(secret).digest() not in b for b in material for secret in secrets))
 check('one-exact-native-admitter' ,f[EXE][0]==(ROOT/'r28o/dbes-host-overlay-admit').read_bytes() and [n for n in f if f[n][0][:4]==b'\x7fELF']==[EXE])
 refuse('wrong-archive-pin',lambda:validate(raw,'0'*64,MHASH))
 refuse('wrong-manifest-pin',lambda:validate(raw,CHASH,'0'*64))
 refuse('truncated',lambda:validate(raw[:-1],sha(raw[:-1]),MHASH))
 refuse('trailing-compressed-byte',lambda:validate(raw+b'x',sha(raw+b'x'),MHASH))
 refuse('concatenated-gzip',lambda:validate(raw+compress(b''),sha(raw+compress(b'')),MHASH))
 z=bytearray(raw);z[4]=1;z=bytes(z);refuse('noncanonical-gzip-mtime',lambda:validate(z,sha(z),MHASH))
 huge=compress(b'\0'*(CAP+1));refuse('expanded-oversize',lambda:validate(huge,sha(huge),MHASH))
 def mutate(n,files,dirs=d,mp=MHASH):
  z=compress(tar_bytes(files,dirs));refuse(n,lambda:validate(z,sha(z),mp))
 for n in sorted(SOURCES):
  a=f.copy();b,mo=a[n];a[n]=(bytes([b[0]^1])+b[1:],mo);mb=dump(manifest(a));a['MANIFEST.json']=(mb,0o644)
  mutate('repinned-and-resealed-source-'+n,a,mp=sha(mb))
 a=f.copy();del a['README.md'];mutate('missing-member',a)
 for n in ('extra','../escape','/escape','docs/../escape','docs//extra'):
  a=f.copy();a[n]=(b'x',0o644);mutate('unsafe-member-'+n,a)
 dirs=d.copy();dirs['launch']=0o755;mutate('wrong-directory-mode',f,dirs)
 a=f.copy();a[EXE]=(a[EXE][0],0o644);mutate('wrong-executable-mode',a)
 for key in COMPAT:
  changed=json.loads(f['MANIFEST.json'][0]);changed['compatibility'][key]='forged';mb=dump(changed);a=f.copy();a['MANIFEST.json']=(mb,0o644)
  mutate('repinned-compatibility-'+key,a,mp=sha(mb))
 for tag,typ in [('symlink',tarfile.SYMTYPE),('hardlink',tarfile.LNKTYPE),('fifo',tarfile.FIFOTYPE),('duplicate',None),('uid',None)]:
  out=io.BytesIO()
  with tarfile.open(fileobj=out,mode='w',format=tarfile.USTAR_FORMAT) as t:
   for n,mo in sorted(d.items()):
    ti=tarfile.TarInfo(n);ti.type=tarfile.DIRTYPE;ti.mode=mo;t.addfile(ti)
   for n,(b,mo) in sorted(f.items()):
    ti=tarfile.TarInfo(n);ti.mode=mo
    if n=='README.md' and typ is not None:ti.type=typ;ti.linkname='NOTICE' if typ!=tarfile.FIFOTYPE else '';t.addfile(ti)
    else:
     if n=='README.md' and tag=='uid':ti.uid=1
     ti.size=len(b);t.addfile(ti,io.BytesIO(b))
     if n=='README.md' and tag=='duplicate':t.addfile(ti,io.BytesIO(b))
  z=compress(out.getvalue());refuse('repinned-tar-'+tag,lambda:validate(z,sha(z),MHASH))
 for name,kind_,size,digest in [('dbes-host-launch-kit-deploy','deploy',21548,'5d1922e945d85534bd65ee591f916877fe279159a42b70b06ae8c289dffe17fe'),('dbes-host-launch-kit-recovery','recovery',7909,'33969914fb6bff08fb3b948285d71559b72d2f1288fe0129da6c53e9faa4876b')]:
  b=(R/name).read_bytes()
  check(name+'-identity-rebuild',len(b)==size and sha(b)==digest and b==layout(kind_) and bytes.fromhex((R/(name+'.hex')).read_text())==b)
  check(name+'-elf64-x86-64',b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(2,62))
  ph=[struct.unpack_from('<IIQQQQQQ',b,64+56*i) for i in range(struct.unpack_from('<H',b,56)[0])]
  check(name+'-static-rx-nx-stack',[(p[0],p[1]) for p in ph]==[(1,5),(0x6474e551,6)])
 overlay=(ROOT/'r28n/dist'/OVERLAY_ARCHIVE).read_bytes();control=(ROOT/'r28k/dist'/COMPAT['control_archive']).read_bytes()
 of,cf=verify_upstream(overlay,control);check('actual-independent-archive-chain',len(of)==13 and len(cf)>0)
 for tag,a,b in [('corrupt-overlay',overlay[:-1],control),('corrupt-control',overlay,control[:-1]),('swapped',control,overlay)]:
  refuse('actual-upstream-'+tag,lambda:verify_upstream(a,b))
 for name in sorted(n for n in SOURCES if n.startswith('trust/')):
  a=f.copy();v,mo=a[name];obj=json.loads(v);obj['format']='forged';a[name]=(dump(obj),mo)
  refuse('independent-trust-record-'+name,lambda:check_chain(a))
 check('new-recovery-domain',MAGIC in (R/'dbes-host-launch-kit-recovery').read_bytes() and b'PZCPIR01' not in (R/'dbes-host-launch-kit-recovery').read_bytes())
 boot=json.loads((R/'dist/BOOTSTRAP.json').read_bytes())
 check('detached-bootstrap-compatibility',boot['compatibility']==COMPAT and boot['archive_sha256']==CHASH and boot['manifest_sha256']==MHASH and len(boot['native_bootstrap'])==2 and all(sha((R/e['path']).read_bytes())==e['sha256'] for e in boot['native_bootstrap']))
 with path.open('w',newline='') as out:
  w=csv.writer(out,lineterminator='\n');w.writerow(['case','result']);w.writerows(ROWS)
 print(len(ROWS),'package and ELF groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
