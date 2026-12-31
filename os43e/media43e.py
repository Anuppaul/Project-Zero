"""Private signed Q35 lab and a repeatable recovery drill on a disposable copy."""
import argparse,json,shutil,struct
from lab43e import fixture,platform,lab,Machine,Path,tempfile,events,sha,code

IMAGES=('release.img','rescue.img','spare.img','work.img','nv.img','vars.fd')
MANIFEST='lab43e.json'

def inventory(root,copy_to=None):
    if root.is_symlink() or not root.is_dir() or root.stat().st_mode&0o077:
        raise ValueError('expected a private lab directory')
    tpm=root/'tpm'
    if tpm.is_symlink() or not tpm.is_dir():raise ValueError('missing private emulator state')
    if copy_to:(copy_to/'tpm').mkdir(mode=0o700)
    items=sorted(tpm.iterdir())
    if not items:raise ValueError('empty emulator state')
    result={}
    for source in [root/name for name in IMAGES]+items:
        if source.is_symlink() or not source.is_file() or source.stat().st_nlink!=1:
            raise ValueError('expected a regular private image')
        key=str(source.relative_to(root))
        result[key]=sha(source.read_bytes())
        if copy_to:shutil.copyfile(source,copy_to/key)
    return result

def prepare(root):
    root.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        assert (m.path/'work.img').read_bytes()==m.raw
        files=inventory(m.path,root)
        assert inventory(root)==files
        desc={'version':1,'primary_bytes':len(m.primary),'files':files}
        (root/MANIFEST).write_text(json.dumps(desc,sort_keys=True,indent=2)+'\n')
        print('PASS private Q35 lab prepared',sha((root/MANIFEST).read_bytes()),flush=True)

def drill(root):
    with tempfile.TemporaryDirectory() as td,lab.Service() as srv:
        dest=Path(td)
        files=inventory(root,dest)
        manifest=root/MANIFEST
        if manifest.is_symlink() or not manifest.is_file():raise ValueError('missing manifest')
        info=json.loads(manifest.read_text())
        if info['version']!=1 or info['files']!=files or inventory(dest)!=files:
            raise ValueError('inconsistent private fixture')
        disk=(dest/'release.img').read_bytes()
        first=lab.bank(disk,0)
        assert first==lab.bank((dest/'rescue.img').read_bytes(),0)
        img=first[512:512+struct.unpack_from('<I',first,16)[0]]
        assert lab.initial(img)==first
        pair=disk[code.media.ID*512+16:code.media.ID*512+32]
        primary=disk[3591*512:3591*512+info['primary_bytes']]
        _,ps=lab.packages()
        m=Machine(dest,1,ps,srv,(dest/'work.img').read_bytes(),img,primary,pair,lab.digest(first))
        m.audit(disk)
        m.damage('blank',True)
        frame=m.boot(True,m.total+lab.abi.BANK,events(*(s[0] for s in m.spans)))
        assert m.boot(False,0,[],True,False)==frame
        assert inventory(root)==files
        print('PASS recovered a copy and cold booted without either recovery disk, source unchanged',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','drill'])
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    with platform('tcg'),lab.profile():
        (prepare if args.action=='prepare' else drill)(args.directory.absolute())
