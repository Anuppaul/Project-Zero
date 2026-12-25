"""Generate C comparison data from exact same pinned fixture; compile C baseline only."""
from layout import fixture,R
import pathlib,subprocess,sys
dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
dirs,files=fixture()
with (dest/'fixture.h').open('w') as f:
 f.write('static const struct { int parent,count; const char *name; } dirdata[9]={\n')
 for p in dirs:
  pp,_,base=p.rpartition('/')
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  f.write(f'{{{dirs.index(pp)},{count},"{base}"}},\n')
 f.write('};\n')
 for i,(p,(b,m)) in enumerate(files.items()):
  f.write(f'static const unsigned char data{i}[]={{'+','.join(map(str,b))+'};\n')
 f.write('static const struct { int parent,mode,size; const char *name; const unsigned char *data; } filedata[33]={\n')
 for i,(p,(b,m)) in enumerate(files.items()):
  pp,_,base=p.rpartition('/');f.write(f'{{{dirs.index(pp)},0{m:o},{len(b)},"{base}",data{i}}},\n')
 f.write('};\n')
for opt in ('O0','O3'):
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('quarantine-c-'+opt))],check=True)
