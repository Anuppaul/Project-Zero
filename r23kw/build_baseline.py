"""Generate exact pinned comparator seed header; compiler only for conventional C."""
import pathlib,hashlib,subprocess,sys
R=pathlib.Path(__file__).resolve().parent
dest=pathlib.Path(sys.argv[1]).resolve();dest.mkdir(parents=True,exist_ok=True)
lines=[]
for label,path,size,digest in [('oldver','r23b/verify-profile',4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d'),('launcher','r23c/launch-static',3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'),('seed','r23kt/verify-profile-fd',6605,'d806e1fce8fc4ba5010dab2eeea5fed971a9ab61ce1ab002199971653d6a5d83')]:
 b=(R.parent/path).read_bytes();assert (len(b),hashlib.sha256(b).hexdigest())==(size,digest)
 lines+=['static const unsigned char '+label+'[]={']+[','.join('0x%02x'%v for v in b[i:i+32])+',' for i in range(0,len(b),32)]+['};']
(dest/'fixture.h').write_text('\n'.join(lines)+'\n')
for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('lifecycle-c-'+opt))],check=True)
