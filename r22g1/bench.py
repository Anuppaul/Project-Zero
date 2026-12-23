"""Run frozen R22-G benchmark with two additional private native builds."""
import pathlib,sys,importlib.util
R=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(R.parent/'r22g'))
spec=importlib.util.spec_from_file_location('frozen_bench',R.parent/'r22g'/'bench.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
oldexe=b.exe
def exe(build,cd):
    return R/('client-'+build) if build in ('16k','64k') else oldexe(build,cd)
b.exe=exe
b.B=('native','16k','64k','dynamic','static','process')
if __name__=='__main__':
    if sys.argv[1]=='summary':b.summary(pathlib.Path(sys.argv[2]))
    else:
        out=pathlib.Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
        b.run(out,pathlib.Path(sys.argv[2]));b.summary(out)
