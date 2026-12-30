"""External deterministic archive layout. The pinned S package is the sole predecessor."""
from pathlib import Path
import gzip, io, sys, tarfile
from pack import records,pinned
import clients
APPS={"ime-display":clients.display}
from identity import CAT
from build import sha

HERE=Path(__file__).resolve().parent
BASE='project-zero-expanded-r30s-lab-linux-x86_64'
NAME=BASE.replace('r30s','r30t')
RPIN='c8f1a060186fd995126bccd5b689b61163162d82ff9061698eedb70a5525171e'

def package(build,dest):
    archive=pinned(HERE.parent/'r30s/dist'/(BASE+'.tar.gz'),RPIN)
    files={}
    with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as src:
        for info in src:
            assert info.isfile() and info.name.startswith(BASE+'/')
            name=info.name[len(BASE)+1:]
            assert name not in files and '..' not in Path(name).parts
            files[name]=(src.extractfile(info).read(),info.mode)
    assert len(files)==85
    del files['SHA256SUMS']
    cat=pinned(build/'expanded.pzc',CAT)
    table=records(cat)
    assert len(table)==174 and list(table.values())[:-1]==list(records(files['catalogs/expanded.pzc'][0]).values())
    for i in (293,):
        files[f'examples/{i}.bin']=table[i][2],0o644
    files['abi/display-state.md']=(HERE/'display-state.md').read_bytes(),0o644
    files['catalogs/expanded.pzc']=cat,0o644
    files['README.md']=(HERE/'KIT.md').read_bytes(),0o644
    inventory='id version bytes alignment permission sha256\n'
    for i,v,b,align,mode in table.values():
        inventory+=f"{i} {v} {len(b)} {align} {['RX','R'][mode]} {sha(b).hex()}\n"
    assert inventory.encode().startswith(files['abi/inventory.txt'][0])
    files['abi/inventory.txt']=inventory.encode(),0o644
    index=files['abi/components.tsv'][0].decode()
    for i,label in [(293,'native composition display view')]:
        index+=f'{i}\t{label}\tR30-T\tr30t/display-state.md\tresearch/R30-T.md\n'
    files['abi/components.tsv']=index.encode(),0o644
    appmap=files['abi/applications.tsv'][0].decode()
    for name,fn in APPS.items():
        elf=(build/name).read_bytes()
        files['examples/'+name]=elf,0o755
        ids=fn()[2]
        assert all(table[i][2] in elf for i in ids)
        appmap+=f'{name}\t{len(elf)}\tstatic native\t{sha(elf).hex()}\t'+','.join(map(str,ids))+'\n'
    files['abi/applications.tsv']=appmap.encode(),0o644
    for k in ['components.tsv','applications.tsv']:
        assert files['abi/'+k][0]==(HERE/'audit'/k).read_bytes()
    manifest=''.join(f'{sha(b).hex()}  {k}\n' for k,(b,_) in sorted(files.items()))
    files['SHA256SUMS']=manifest.encode(),0o644
    dest.mkdir(parents=True,exist_ok=True)
    out=dest/(NAME+'.tar.gz')
    with out.open('wb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as t:
            for name,(b,mode) in sorted(files.items()):
                info=tarfile.TarInfo(NAME+'/'+name)
                info.mode=mode
                info.size=len(b)
                t.addfile(info,io.BytesIO(b))
    print('R30-T archive',len(files),'files',out.stat().st_size,'bytes',sha(out.read_bytes()).hex())

if __name__=='__main__':
    package(Path(sys.argv[1]),Path(sys.argv[2]))
