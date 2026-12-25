"""External C dispatcher comparison only. Both reconstruct identical pinned bytes."""
from layout import R,PINS,components
import pathlib,subprocess,sys
dest=pathlib.Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
prefix,shared=components()
with (dest/'components.h').open('w') as f:
 for k,b in [*prefix.items(),('shared',shared)]:
  f.write('static const unsigned char '+k+'[]={'+','.join(map(str,b))+'};\n')
 f.write('static const struct {const unsigned char *p;size_t n;} images[]={'+','.join('{'+k+',sizeof '+k+'}' for k in prefix)+'};\n')
 f.write('static const char *names[]={'+','.join('"'+v[0].rsplit('/',1)[1]+'"' for v in PINS.values())+'};\n')
for opt in ('O0','O3'):
 subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('sdk-c-'+opt))],check=True)
