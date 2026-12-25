"""Compiler is only used for the conventional comparison implementations."""
import pathlib,subprocess as sp,sys
R=pathlib.Path(__file__).resolve().parent;D=pathlib.Path(sys.argv[1]).resolve();D.mkdir(parents=True,exist_ok=True)
for opt in ('O0','O3'):
 sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s',str(R/'decoder.c'),'-o',str(D/('decode-c-'+opt))],check=True)
 for v in (1,2):
  sp.run(['gcc','-std=c11','-Wall','-Wextra','-Werror','-'+opt,'-s','-DV2='+str(v-1),str(R/'app/logcount.c'),'-o',str(D/(f'logcount-v{v}-c-'+opt))],check=True)
