from catalog import R,DEST,STAGE,N,D,CHASH,DHASH,bundle,components
import pathlib,subprocess,sys
dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
_,_,ds,files=bundle();_,ver,_=components()
with (dest/'fixture.h').open('w') as f:
 f.write(f'#define STAGE "{STAGE}"\n#define DEST "{DEST}"\n#define NLEN {N}\n#define DLEN {D}\n#define NDIRS {len(ds)}\n#define NFILES {len(files)}\n#define VER_INDEX {list(files).index("bin/verify-kit")}\n')
 for k,b in [('chash',bytes.fromhex(CHASH)),('dhash',bytes.fromhex(DHASH)),('verifier',ver)]:f.write('static const unsigned char '+k+'[]={'+','.join(map(str,b))+'};\n')
 f.write('static const struct {int parent;const char *name;} dirs[]={\n')
 for p in ds:
  pp,_,n=p.rpartition('/');f.write(f'{{{ds.index(pp)},"{n or "."}"}},\n')
 f.write('};\ntypedef struct {int parent;size_t offset,size;mode_t mode;const char *name;} File;\nstatic const File files[]={\n')
 for p,(off,n,m,d) in files.items():
  parent,_,b=p.rpartition('/');f.write(f'{{{ds.index(parent)},{off},{n},0{m:o},"{b}"}},\n')
 f.write('};\n')
for opt in ('O0','O3'):
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-lz','-o',str(dest/('install-c-'+opt))],check=True)
