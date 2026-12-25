"""Compile conventional comparator only; embed exact frozen KV and KW images."""
from layout import KH,R
import pathlib,subprocess,sys
dest=pathlib.Path(sys.argv[1]).resolve();dest.mkdir(parents=True,exist_ok=True)
lines=[]
for label,path,size,digest in [('kv','r23kv/sync-stage-native',61816,'d9c5cfaba4b0c1a6ac5e2b3a31aa6683a7ff3fe65e3ee94a00da4bd9825ea5cc'),('kw','r23kw/lifecycle-native',22915,'b1050466d8d3045690dafda0bbc245ecd5944533acaf717c1117001f475d70af')]:
 b=KH.pinned(path,size,digest);lines+=['static const unsigned char '+label+'[]={']+[','.join('0x%02x'%v for v in b[i:i+32])+',' for i in range(0,len(b),32)]+['};']
(dest/'fixture.h').write_text('\n'.join(lines)+'\n')
for opt in ('O0','O3'):subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-I',str(dest),str(R/'baseline.c'),'-o',str(dest/('install-c-'+opt))],check=True)
