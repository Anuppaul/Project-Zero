"""Run a fresh suite into a new, private directory, leaving committed logs intact."""
import argparse,subprocess,sys
from verify43h import Path,HERE,check,verify,SIZES

if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--suite',choices=tuple(SIZES),help='run just one named suite')
    options=parser.parse_args()
    root=options.directory.absolute()
    root.mkdir(mode=0o700)
    for key,n in SIZES.items():
        if options.suite and key!=options.suite:continue
        task={'power':'power','binding':'binding','deny':'denial','storage':'storage','drill':'drill'}.get(key,'lab')
        args=[sys.executable,'-B','-u',str(HERE/(task+'43h.py'))]
        if task=='lab':args.append(str(n))
        path=root/(key+'.log')
        print('RUN',key,path,flush=True)
        with path.open('xb') as f:subprocess.run(args,check=True,stdout=f,stderr=subprocess.STDOUT)
        check(key,path.read_text())
        print('PASS',key,flush=True)
    if not options.suite:verify(root)
