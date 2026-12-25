"""Generate comparator's frozen catalog header and compile C only."""
import subprocess,sys
from catalog import *
def main(dest):
 dest.mkdir(parents=True,exist_ok=True);_,_,dirs,files=bundle()
 lines=['typedef struct {int parent,count;const char *name;} Dir;','typedef struct {int parent;unsigned size,mode;const char *name;unsigned char digest[32];} File;','static const Dir dirs[]={']
 for p in dirs:
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  lines.append('{%d,%d,"%s"},'%(dirs.index(p.rpartition('/')[0]),count,p.rpartition('/')[2] or '.'))
 lines+=['};','static const File filedata[]={']
 for p,(_,n,m,d) in files.items():lines.append('{%d,%d,%d,"%s",{%s}},'%(dirs.index(p.rpartition('/')[0]),n,m,p.rpartition('/')[2],','.join('0x'+d[i:i+2] for i in range(0,64,2))))
 lines+=['};','static const char *names[]={'+','.join('"'+n+'"' for n in NAMES)+'};']
 (dest/'fixture.h').write_text('\n'.join(lines)+'\n')
 for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('recover-c-'+opt))],check=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
