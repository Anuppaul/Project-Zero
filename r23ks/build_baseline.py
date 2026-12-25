"""Comparator-only C build, using exact same pinned child images."""
from layout import *
import subprocess
def main(dest):
 dest.mkdir(parents=True,exist_ok=True);p=components();lines=['#include <stddef.h>']
 for k,b in p.items():
  lines.append('static const unsigned char img_'+k+'[]={')
  for i in range(0,len(b),32):lines.append(','.join('0x%02x'%x for x in b[i:i+32])+',')
  lines.append('};')
 lines+=['static const struct {const unsigned char *p;size_t n;} images[]={'+','.join('{img_'+k+',sizeof img_'+k+'}' for k in p)+'};','static const char *names[]={'+','.join('"'+PINS[k][0].rsplit('/',1)[1]+'"' for k in p)+'};']
 (dest/'components.h').write_text('\n'.join(lines)+'\n')
 for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('deploy-c-'+opt))],check=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
