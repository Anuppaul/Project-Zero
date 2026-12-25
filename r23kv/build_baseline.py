"""Generate comparator fixture header; C compilation is comparison only."""
from layout import R,KU
import sys,pathlib,subprocess,struct
def build(dest):
 dest.mkdir(parents=True,exist_ok=True)
 b=KU.pinned('r23ku/stage-native',53123,'205af3a7d7bf6c76e1bf2228352b95ea89232871af4f8ba3c270b94436c2725f')
 *_,dt,ft=KU.constants()
 lines=['static const unsigned char seed[]={']
 lines+= [','.join('0x%02x'%v for v in b[i:i+32])+',' for i in range(0,len(b),32)]
 lines+=['};','static const struct {unsigned parent;const char *name;} dirs[]={']
 for par,name in struct.iter_unpack('<I24s',dt):lines.append('{%d,"%s"},'%(par,name.rstrip(b'\0').decode()))
 lines+=['};','static const struct {unsigned parent,size,mode;const char *name;} files[]={']
 for par,kind,off,n,m,name in struct.iter_unpack('<IIIII64s',ft):lines.append('{%d,%d,%d,"%s"},'%(par,n,m,name.rstrip(b'\0').decode()))
 lines+=['};'];(dest/'fixture.h').write_text('\n'.join(lines)+'\n')
 for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('sync-c-'+opt))],check=True)
if __name__=='__main__':build(pathlib.Path(sys.argv[1]).resolve())
