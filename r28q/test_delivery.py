"""Independent release set, parent provenance, metadata and ELF evidence."""
import csv,os,pathlib,struct,sys,tempfile
from delivery import *
from layout import layout,SELECTORS
from test_native import refuse
ROWS=[]
def check(n,v):assert v,n;ROWS.append((n,'PASS'))
def main(out):
 a=sources();check('flat-set-exact-16-members',len(a)==16 and sum(map(len,a.values()))==652911)
 check('exact-delivery-manifest',a[MANIFEST]==(R/'dist/DELIVERY.json').read_bytes() and sha(a[MANIFEST])=='33af717e177b45fa4282eb09173ce222026df6ced0a624490c3892cc74ba872b')
 for n,e in PINS.items():check('frozen-parent-source-'+n,a[n]==(ROOT/e['source']).read_bytes() and sha(a[n])==e['sha256'])
 of,cf,kit=crosscheck(a);check('three-exact-upstream-archive-chains',len(of)==13 and len(cf)==21 and len(kit)==13)
 for n in a:
  b=a.copy();b[n]=bytes([b[n][0]^1])+b[n][1:];check('crosscheck-refusal-'+n,refuse(lambda:crosscheck(b)))
 b=a.copy();b[MANIFEST]=dump({**metadata(),'source_commit':'0'*40});check('repinned-manifest-refusal',refuse(lambda:crosscheck(b)))
 for name,(_,archive,*_) in PLANES.items():
  b=a.copy();b[archive]=a[PLANES[next(n for n in PLANES if n!=name)][1]];check('wrong-plane-archive-'+name,refuse(lambda:crosscheck(b)))
  b=a.copy();b[name+'-BOOTSTRAP.json']=dump({**json.loads(a[name+'-BOOTSTRAP.json']),'archive_sha256':'0'*64});check('repinned-bootstrap-'+name,refuse(lambda:crosscheck(b)))
 b=a.copy();b['extra']=b'x';check('inventory-extra-refusal',refuse(lambda:crosscheck(b)))
 b=a.copy();del b[MANIFEST];check('inventory-missing-refusal',refuse(lambda:crosscheck(b)))
 with tempfile.TemporaryDirectory(dir=ROOT,prefix='.r28q-delivery-') as td:
  root=pathlib.Path(td);x=root/'one';y=root/'two';assemble(x);assemble(y)
  check('independent-reproducible-flat-materialization',verify(x)==verify(y)==a)
  check('no-overwrite-assembly',refuse(lambda:assemble(x)) and verify(x)==a)
  q=x/MANIFEST;b=q.read_bytes();q.chmod(0o600);check('external-wrong-mode-refusal',refuse(lambda:verify(x)));q.chmod(0o644)
  q.unlink();check('external-missing-refusal',refuse(lambda:verify(x)));q.write_bytes(b);q.chmod(0o644)
  q.unlink();q.symlink_to(y/MANIFEST);check('external-symlink-refusal',refuse(lambda:verify(x)));q.unlink()
  os.link(y/MANIFEST,q);check('external-hardlink-refusal',refuse(lambda:verify(x)));q.unlink()
  os.mkfifo(q,0o644);check('external-fifo-refusal',refuse(lambda:verify(x)));q.unlink();q.write_bytes(b);q.chmod(0o644)
  (x/'extra').write_bytes(b'x');check('external-extra-refusal',refuse(lambda:verify(x)));(x/'extra').unlink()
  x.chmod(0o755);check('external-nonprivate-root-refusal',refuse(lambda:verify(x)));x.chmod(0o700)
  check('external-exact-restored',verify(x)==a)
 b=(R/'dbes-release-run').read_bytes()
 check('literal-native-identity-rebuild',b==layout() and bytes.fromhex((R/'dbes-release-run.hex').read_text())==b and len(b)==13032 and sha(b)=='823df8c1626a11a2a85cae1c619aeda3adedd805bafafa9f8975eeb0464f1fe5')
 check('ELF64-x86-64-exec',b[:7]==b'\x7fELF\x02\x01\x01' and struct.unpack_from('<HH',b,16)==(2,62))
 ph=[struct.unpack_from('<IIQQQQQQ',b,64+56*i) for i in range(struct.unpack_from('<H',b,56)[0])]
 check('static-RX-NX-stack',[(t[0],t[1]) for t in ph]==[(1,5),(0x6474e551,6)])
 boot=(R/'dist/BOOTSTRAP.json').read_bytes();obj=json.loads(boot);entry=obj['native_dispatcher']
 check('detached-bootstrap-exact-link',sha(boot)=='a87d84d29f18b138f7ba26ac75422020c65ae108cfd6840bbe1c850df144bbe9' and dump(obj)==boot and obj['delivery_manifest_sha256']==sha(a[MANIFEST]) and obj['delivery_file_count']==len(a) and entry['sha256']==sha(b) and entry['size']==len(b) and entry['hex_sha256']==sha((R/'dbes-release-run.hex').read_bytes()))
 check('fixed-26-selectors-no-generic-exec',len(SELECTORS)==26 and all(n.encode()+b'\0' in b for n in SELECTORS))
 secrets=[b'Project Zero R28-H PUBLIC LAB ROOT ONLY',*[b'Project Zero R28-H PUBLIC LAB RELEASE '+x+b' ONLY' for x in (b'A',b'B',b'C')]]
 check('no-public-lab-seeds-in-delivery',all(secret not in v and hashlib.sha256(secret).digest() not in v for v in [b,*a.values()] for secret in secrets))
 with out.open('w',newline='') as f:
  w=csv.writer(f,lineterminator='\n');w.writerow(('case','result'));w.writerows(ROWS)
 print(len(ROWS),'delivery and ELF case groups PASS')
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
