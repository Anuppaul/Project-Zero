"""Deterministic archive packing from the pinned predecessor and reproduced R30-Q outputs."""
import gzip
import io
import sys
import tarfile
from pathlib import Path
from build import HERE, ROOT, pinned, sha, records
from window import CAT

BASE='project-zero-expanded-r30n-lab-linux-x86_64'
NAME='project-zero-expanded-r30q-lab-linux-x86_64'
ARCHIVE='e84bdf9e6bb3bc8afe10ab25309d88209f2b5f94a7eaf6777e4c64a2f7c33e2e'

def package(folder,out):
    src=ROOT/'r30next/dist'/(BASE+'.tar.gz')
    raw=pinned(src,ARCHIVE)
    files={}
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as t:
        for member in t:
            assert member.isfile() and member.name.startswith(BASE+'/')
            files[member.name[len(BASE)+1:]]=(t.extractfile(member).read(),member.mode)
    assert len(files)==69
    del files['SHA256SUMS']
    files['abi/r30n.md']=files.pop('README.md')
    files['README.md']=((HERE/'KIT.md').read_bytes(),0o644)
    files['abi/input.md']=((HERE/'input.md').read_bytes().replace(b'../r30next/textinput.md', b'textinput.md'),0o644)
    files['licenses/README.md']=(b'Inherited license texts cover the packaged data and code as described in NOTICE and LICENSE. The desktop client uses host GTK 3, GDK 3, GObject, GLib, Pango, glibc, the system ELF loader and installed fonts. These host libraries, fonts and GTK input modules are not bundled. The archive includes the original Project Zero notice. The PZ-001 application itself is not part of this kit.\n',0o644)
    cat=pinned(folder/'expanded.pzc',CAT)
    table=records(cat)
    assert list(table)[-1]==288 and len(table)==169
    files['catalogs/expanded.pzc']=(cat,0o644)
    files['examples/288.bin']=(table[288][2],0o644)
    inventory='id version bytes alignment permission sha256\n'
    for k,v,b,al,mode in table.values():
        inventory+=f"{k} {v} {len(b)} {al} {['RX','R'][mode]} {sha(b).hex()}\n"
    assert inventory.encode().startswith(files['abi/inventory.txt'][0])
    files['abi/inventory.txt']=(inventory.encode(),0o644)
    for exe in ('ime-window','ime-scalar'):
        b=(folder/exe).read_bytes()
        assert b==(HERE/exe).read_bytes() and b.count(table[288][2])==1
        files['examples/'+exe]=(b,0o755)
    manifest=''.join(f'{sha(b).hex()}  {k}\n' for k,(b,_) in sorted(files.items()))
    files['SHA256SUMS']=(manifest.encode(),0o644)
    out.mkdir(parents=True,exist_ok=True)
    dest=out/(NAME+'.tar.gz')
    with dest.open('wb') as f,gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as gz:
        with tarfile.open(fileobj=gz,mode='w',format=tarfile.USTAR_FORMAT) as t:
            for key,(data,mode) in sorted(files.items()):
                info=tarfile.TarInfo(NAME+'/'+key)
                info.mode=mode
                info.size=len(data)
                t.addfile(info,io.BytesIO(data))
    print(len(files),'members',dest.stat().st_size,'bytes',sha(dest.read_bytes()).hex())

if __name__=='__main__':
    package(Path(sys.argv[1]),Path(sys.argv[2]))
