"""Generate only metadata for independent conventional C verifier; no native compiler."""
from catalog import R,sha,directories
from pack import files
import pathlib,subprocess,sys
dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True);f=files();ds=directories(f)
with (dest/'fixture.h').open('w') as o:
 o.write('static const struct {int parent,count;const char *name;} dirs[]={\n')
 for d in ds:
  p,_,n=d.rpartition('/');c=sum(x.rpartition('/')[0]==d for x in ds[1:])+sum(x.rpartition('/')[0]==d for x in f)
  o.write(f'{{{ds.index(p)},{c},"{n or "."}"}},\n')
 o.write('};\ntypedef struct{int parent,mode,self;size_t size;const char *name;unsigned char digest[32];} File;\nstatic const File filedata[]={\n')
 for n,(b,m,_) in sorted(f.items()):
  p,_,base=n.rpartition('/');o.write(f'{{{ds.index(p)},0{m:o},{int(n=="bin/verify-kit")},{len(b)},"{base}",{{'+','.join(map(str,bytes.fromhex(sha(b))))+'}},\n')
 o.write('};\n')
for opt in ('O0','O3'):
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('verify-c-'+opt))],check=True)
