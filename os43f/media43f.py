"""Prepare a private sealed lab, then exercise GPT recovery on a copy only."""
from lab43f import prior,lab,fixture,platform,Path,tempfile,struct,sha,erase,ALL,boot,check_gpt
from media43e import inventory
import argparse,json
MANIFEST='lab43f.json'

def prepare(root):
    root.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:
        check_gpt(m.original)
        assert (m.path/'work.img').read_bytes()==m.raw
        files=inventory(m.path,root)
        assert files==inventory(root)
        desc={'profile':'R43-F','primary_bytes':len(m.primary),'files':files}
        (root/MANIFEST).write_text(json.dumps(desc,sort_keys=True,indent=2)+'\n')
        print('PASS private signed fixture',sha((root/MANIFEST).read_bytes()),flush=True)

def drill(root):
    with tempfile.TemporaryDirectory() as td,lab.Service() as srv:
        dest=Path(td)
        manifest=root/MANIFEST
        if manifest.is_symlink() or not manifest.is_file():raise ValueError('missing manifest')
        info=json.loads(manifest.read_text())
        files=inventory(root,dest)
        if info['profile']!='R43-F' or info['files']!=files or inventory(dest)!=files:
            raise ValueError('inconsistent lab')
        disk=(dest/'release.img').read_bytes()
        check_gpt(disk)
        first=lab.bank(disk,0)
        assert lab.bank((dest/'rescue.img').read_bytes(),0)==first
        img=first[512:512+struct.unpack_from('<I',first,16)[0]]
        assert first==lab.initial(img)
        _,ps=lab.packages()
        pair=disk[51200016:51200032]
        primary=disk[3591*512:3591*512+info['primary_bytes']]
        m=prior.Machine(dest,1,ps,srv,(dest/'work.img').read_bytes(),img,primary,pair,lab.digest(first))
        m.audit(disk)
        # Isolate native checksum, name and signature handling from OVMF.
        damaged=erase(bytearray(disk),['pmbr'])
        damaged[512+16]^=0x80
        damaged[131071*512+2]^=1
        damaged[1024+56]^=2
        damaged[131039*512+184]^=4
        m.disk.write_bytes(damaged)
        frame=boot(m,ALL)
        print('PASS damaged checksums, signature and both partition names',flush=True)
        damaged=bytearray(m.damage('blank',True))
        m.disk.write_bytes(erase(damaged,ALL))
        assert boot(m,ALL,tuple(s[0] for s in m.spans),True)==frame
        assert m.boot(False,0,[],True,False)==frame
        assert inventory(root)==files and json.loads(manifest.read_text())==info
        print('PASS repeatable copy drill, independent cold boot and unchanged source',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['prepare','drill'])
    parser.add_argument('directory',type=Path)
    args=parser.parse_args()
    with platform('tcg'),lab.profile():
        (prepare if args.action=='prepare' else drill)(args.directory.absolute())
