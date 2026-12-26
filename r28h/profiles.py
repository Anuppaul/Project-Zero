"""External pinned two-profile layout. Exact old RC2 and new R28-F only."""
import importlib.util,pathlib,tarfile,io,gzip,hashlib
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
def load(path,name):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
C=load('r28g/catalog.py','_r28h_current')
class Baseline:
 DEST='project-zero-dbes-1.0.0-rc.2-lab-linux-x86_64'
 STAGE='.pz-dbes-stage-1.0.0-rc.2-lab'
 CHASH='1362c6ee85e27506fa15da373470dffd3a466d175774afddea5bd4476a26eb64'
 DHASH='eded7401ba5a3904c5de6caf9af4c70049651afa5381db9bd3025c9552ca9312'
 def bundle(self):
  comp=(ROOT/'r28e/dist'/(self.DEST+'.tar.gz')).read_bytes()
  assert len(comp)==112853 and C.sha(comp)==self.CHASH
  plain=gzip.decompress(comp);assert len(plain)==604160 and C.sha(plain)==self.DHASH
  new=(ROOT/'r28f/dist'/(C.DEST+'.tar.gz')).read_bytes()
  nf,nd,_=C.validate(new,C.CHASH,C.MHASH)
  dirs=[];files={}
  with tarfile.open(fileobj=io.BytesIO(plain),mode='r:') as t:
   for m in t:
    assert m.name==self.DEST or m.name.startswith(self.DEST+'/')
    assert m.uid==m.gid==m.mtime==0 and not m.uname and not m.gname and not m.linkname and not m.pax_headers
    p=m.name[len(self.DEST):].lstrip('/');assert p not in dirs and p not in files
    q='legacy-rc2'+('/'+p if p else '')
    if m.isdir():assert m.mode==(0o755 if p else 0o700) and nd[q]==m.mode;dirs.append(p)
    else:
     assert m.type==tarfile.REGTYPE
     b=plain[m.offset_data:m.offset_data+m.size];assert nf[q]==(b,m.mode)
     files[p]=(m.offset_data,m.size,m.mode,C.sha(b))
  assert len(dirs)==29 and len(files)==91 and dirs[0]==''
  assert set(x[11:] for x in nf if x.startswith('legacy-rc2/'))==set(files)
  assert set(x[11:] for x in nd if x.startswith('legacy-rc2/'))==set(dirs[1:])
  return comp,plain,dirs,files
 def modes(self):return {p:0o755 if p else 0o700 for p in self.bundle()[2]}
A=Baseline()
