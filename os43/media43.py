"""Persistent offline disposable dev lab. No physical device paths."""
from lab43 import *
import media42,argparse,fcntl

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action',choices=['prepare','run','advance'])
    cli.add_argument('directory',type=Path)
    opts=cli.parse_args()
    path=opts.directory.absolute()
    if opts.action=='prepare':
        path.mkdir(mode=0o700)
        with profile(),Service() as s:init(path,2,*packages(),s)
        return
    if path.stat().st_mode&0o077:raise ValueError('use a private directory')
    for f in ('release.img','rescue.img','work.img','vars.fd','nv.img'):
        file=path/f
        if not file.is_file() or file.is_symlink():raise ValueError(f)
    if not (path/'tpm').is_dir() or (path/'tpm').is_symlink():raise ValueError('missing TPM')
    real=subprocess.Popen
    def attach(args,**kw):
        if '-machine' in args:
            args=args+['-drive','format=raw,if=ide,index=1,cache=writeback,file=rescue.img,werror=report,rerror=report']
        return real(args,**kw)
    with (path/'work.img').open('rb') as disk,patch.object(subprocess,'Popen',attach):
        fcntl.flock(disk,fcntl.LOCK_EX|fcntl.LOCK_NB)
        media42.run(path,opts.action=='advance')
    if opts.action=='advance':
        disks=[(path/f).read_bytes() for f in ('release.img','rescue.img')]
        slot=bank(disks[0],1)
        assert slot==bank(disks[1],1) and enroll(str(path/'tpm'))==anchor42(slot)
        print('PASS offline release, archive and committed anchor match',t.sha(slot))
if __name__=='__main__':main()
