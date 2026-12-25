"""Conventional comparator build; exact frozen embedded components."""
import pathlib,subprocess,sys,struct
from layout import *
def main(dest):
 dest.mkdir(parents=True,exist_ok=True);kg,v,l,ix,sha,dt,ft=constants();kt=pinned('r23kt/verify-profile-fd',6605,'d806e1fce8fc4ba5010dab2eeea5fed971a9ab61ce1ab002199971653d6a5d83')
 lines=['typedef struct {int parent;const char *name;} Dir;','typedef struct {int parent,kind;unsigned offset,size,mode;const char *name;} File;','static const Dir dirs[]={']
 for parent,name in struct.iter_unpack('<I24s',dt):lines.append('{%d,"%s"},'%(parent,name.rstrip(b'\0').decode()))
 lines+=['};','static const File files[]={']
 for par,k,off,n,m,name in struct.iter_unpack('<IIIII64s',ft):lines.append('{%d,%d,%d,%d,%d,"%s"},'%(par,k,off,n,m,name.rstrip(b'\0').decode()))
 lines+=['};']
 for label,b in [('kg',kg),('oldver',v),('launcher',l),('fdver',kt),('index_data',ix),('tarhash',bytes.fromhex('d2d2464c74fe93416ba65ff91fc8aa4332262a61b63e96d27a633dab928c866b'))]:
  lines.append('static const unsigned char '+label+'[]={')
  for i in range(0,len(b),32):lines.append(','.join('0x%02x'%x for x in b[i:i+32])+',')
  lines.append('};')
 (dest/'fixture.h').write_text('\n'.join(lines)+'\n')
 for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('stage-c-'+opt))],check=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
