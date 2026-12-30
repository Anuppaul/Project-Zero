"""External deterministic archive layout. The pinned Q package is the sole predecessor."""
from pathlib import Path
import csv, gzip, io, sys, tarfile
from window import CAT, records, pinned
from build import sha

HERE=Path(__file__).resolve().parent
BASE='project-zero-expanded-r30q-lab-linux-x86_64'
NAME=BASE.replace('r30q','r30r')
QPIN='7b64365391f6c32f51650d918b79ec00d54198d5b10abb55962d27202d8f4cbe'

def package(build,dest):
    archive=pinned(HERE.parent/'r30q/dist'/(BASE+'.tar.gz'),QPIN)
    files={}
    with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as src:
        for info in src:
            assert info.isfile() and info.name.startswith(BASE+'/')
            name=info.name[len(BASE)+1:]
            assert name not in files and '..' not in Path(name).parts
            files[name]=(src.extractfile(info).read(),info.mode)
    assert len(files)==75
    del files['SHA256SUMS']
    cat=pinned(build/'expanded.pzc',CAT)
    table=records(cat)
    assert len(table)==170 and list(table.values())[:-1]==list(records(files['catalogs/expanded.pzc'][0]).values())
    app=(build/'ime-visual').read_bytes()
    assert app==(HERE/'ime-visual').read_bytes()
    assert all(app.count(table[i][2])==1 for i in [288,289])
    files['examples/ime-window']=app,0o755
    files['examples/289.bin']=table[289][2],0o644
    files['catalogs/expanded.pzc']=cat,0o644
    files['README.md']=(HERE/'KIT.md').read_bytes(),0o644
    files['abi/visual.md']=(HERE/'input.md').read_bytes(),0o644
    inventory='id version bytes alignment permission sha256\n'
    for i,v,b,align,mode in table.values():
        inventory+=f"{i} {v} {len(b)} {align} {['RX','R'][mode]} {sha(b).hex()}\n"
    assert inventory.encode().startswith(files['abi/inventory.txt'][0])
    files['abi/inventory.txt']=inventory.encode(),0o644
    with (HERE/'audit/provenance.tsv').open() as f:
        q=list(csv.DictReader(f,delimiter='\t'))
    assert [int(row['id']) for row in q]==list(table)[:-1]
    index='id\tcomponent\torigin\trepository_abi\trepository_evidence\n'
    for row in q:
        assert row['sha256']==sha(table[int(row['id'])][2]).hex()
        index+='\t'.join(row[x] for x in ['id','component','origin_milestone','abi_path','historical_evidence'])+'\n'
    index+='289\tvisual caret movement and selection\tR30-R\tr30r/input.md\tresearch/R30-R.md\n'
    files['abi/components.tsv']=index.encode(),0o644
    with (HERE/'audit/consumers.tsv').open() as f:
        rows=list(csv.reader(f,delimiter='\t'))
    assert len(rows)==16
    for row in rows[1:]:
        blob=files['examples/'+row[0]][0]
        if row[0]=='ime-window':
            row[1],row[3],row[4]=str(len(app)),sha(app).hex(),'288,289'
        assert len(blob)==int(row[1]) and sha(blob).hex()==row[3]
        assert all(table[int(i)][2] in blob for i in row[4].split(','))
    files['abi/applications.tsv']=''.join('\t'.join(row)+'\n' for row in rows).encode(),0o644
    for k in ['components.tsv','applications.tsv']:
        assert files['abi/'+k][0] == (HERE/'audit'/k).read_bytes()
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
    print('R30-R archive',len(files),'files',out.stat().st_size,'bytes',sha(out.read_bytes()).hex())

if __name__=='__main__':
    package(Path(sys.argv[1]),Path(sys.argv[2]))
