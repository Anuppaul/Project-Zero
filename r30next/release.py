"""Assemble a reproducible lab kit. All linked instructions originate in the catalog or consumers."""
import sys,io,struct,gzip,tarfile,hashlib,subprocess
from pathlib import Path
import build
from build import HERE,ROOT,sha
import database,workers,media,display,textinput,card
import motion,paint,library,files,net
from r30e import window as navigator
from r30f import window as preferences
sys.path.insert(0,str(ROOT/'r30f'))
modules=[(m.name,m.code) for m in [database,workers,media,display,textinput,card,motion,paint,library,files,net]]
modules+=[('navigation-window',navigator.code),('preferences-window',preferences.code)]
tag='project-zero-expanded-r30n-lab-linux-x86_64'
def parse(raw):
    magic,v,n,total,r=struct.unpack_from('<8s4I',raw)
    start=24+n*56
    assert (magic,v,n,total,r)==(b'PZCAT01\0',1,168,len(raw)-start,0)
    t={};inv='id version bytes alignment permission sha256\n'
    for i in range(n):
        off=24+i*56
        k,v,size,align,mode,res,digest=struct.unpack_from('<6I32s',raw,off)
        data=raw[start:start+size];start+=size
        assert k not in t and v and size and align>0 and not align&(align-1) and mode in (0,1) and not res
        assert len(data)==size and sha(data)==digest
        t[k]=(k,v,data,align,mode)
        inv+=f"{k} {v} {size} {align} {['RX','R'][mode]} {digest.hex()}\n"
    assert start==len(raw)
    assert list(t.values())[:152]==build.entries()
    assert len(t)==168 and sum(row[4] for row in t.values())==14
    assert list(t)[152:]==[*range(247,251),*range(257,261),*range(267,271),277,278,279,287]
    return t,inv.encode()

def assemble(src,folder):
    raw=(src/'expanded.pzc').read_bytes()
    t,inventory=parse(raw)
    bundle={}
    with tarfile.open(ROOT/'r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz') as archive:
        for item in archive:
            if item.name in ('LICENSE','NOTICE','bin/pz-core','abi/core.md','licenses/CC-BY-4.0.txt'):
                bundle[item.name]=archive.extractfile(item).read()
    for rel,name in [('r30c/FONT-LICENSE.txt','DejaVu'),('r30cc/FONT-LICENSE.txt','Noto'),('r30cb/UNICODE-LICENSE.txt','Unicode')]:
        bundle['licenses/'+name+'.txt']=(ROOT/rel).read_bytes()
    bundle['catalogs/expanded.pzc']=raw
    bundle['bin/pz-sdk-expanded']=(ROOT/'r30ci/fixtures/pz-sdk-expanded').read_bytes()
    bundle['abi/inventory.txt']=inventory
    bundle['README.md']=(HERE/'KIT.md').read_bytes()
    for p in ['database','workers','media','textinput','display']:
        bundle['abi/'+p+'.md']=(HERE/(p+'.md')).read_bytes()
    for n in list(t)[130:]:
        path=src if n>246 else ROOT/'r30gk/fixtures'
        assert (path/f'{n}.bin').read_bytes()==bytes.fromhex((path/f'{n}.hex').read_text())==t[n][2]
        bundle[f'examples/{n}.bin']=t[n][2]
    for name,_ in modules:
        source=next(d/name for d in [src,ROOT/'r30gk/fixtures',ROOT/'r30e/fixtures',ROOT/'r30f/fixtures'] if (d/name).is_file())
        bundle['examples/'+name]=source.read_bytes()
    bundle['SHA256SUMS']=''.join(sha(b).hex()+'  '+k+'\n' for k,b in sorted(bundle.items())).encode()
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'inventory.txt').write_bytes(inventory)
    dest=folder/(tag+'.tar.gz')
    with dest.open('wb') as output,gzip.GzipFile(filename='',fileobj=output,mode='wb',mtime=0,compresslevel=9) as g:
        with tarfile.open(fileobj=g,mode='w',format=tarfile.USTAR_FORMAT) as archive:
            for k,b in sorted(bundle.items()):
                item=tarfile.TarInfo(tag+'/'+k);item.size=len(b)
                item.mode=0o755 if k.startswith('bin/') or k in ['examples/'+n for n,_ in modules] else 0o644
                archive.addfile(item,io.BytesIO(b))
    print('kit',dest.name,len(bundle),dest.stat().st_size,sha(dest.read_bytes()).hex())
    return dest

def replay(root):
    raw=(root/'catalogs/expanded.pzc').read_bytes()
    t,inventory=parse(raw)
    assert (root/'abi/inventory.txt').read_bytes()==inventory
    subprocess.run(['sha256sum','--quiet','-c','SHA256SUMS'],cwd=root,check=True)
    selector=root/'bin/pz-sdk-expanded'
    core=root/'bin/pz-core'
    for name,code in modules:
        body,rs,ids=code()
        parts=[(0,0,body,16,0)]+[t[i] for i in ids]
        desc=b''.join(struct.pack('<6I',i,v,len(b),len(b),al,k)+sha(b) for i,v,b,al,k in parts)
        refs=b''.join(struct.pack('<6I',*row) for row in rs)
        packet=b'PZSDK01\0'+struct.pack('<8I',1,len(raw),len(parts),len(rs),0,0,len(body),0)+raw+desc+refs+body
        linked=subprocess.check_output([selector,sha(raw).hex()],input=packet,timeout=6)
        assert linked==(root/'examples'/name).read_bytes(),name
        subprocess.run([core,'inspect'],input=linked,capture_output=True,timeout=5,check=True)
        off=struct.unpack_from('<Q',linked,32)[0]
        step,count=struct.unpack_from('<HH',linked,54)
        assert linked[:7]==bytes.fromhex('7f454c46020101') and count
        for i in range(count):
            kind,flags=struct.unpack_from('<II',linked,off+step*i)
            assert kind not in (2,3) and flags&3!=3
        if name=='ime-card':
            for wrong,data in [('00'*32,packet),(sha(raw).hex(),packet[:-1]),(sha(raw).hex(),packet[:64]+bytes([packet[64]^1])+packet[65:])]:
                p=subprocess.run([selector,wrong],input=data,capture_output=True,timeout=6)
                assert p.returncode>0 and not p.stdout
    print('PASS: all 13 packaged consumers linked byte-for-byte, inspected, and 3 invalid requests rejected')
if __name__=='__main__':
    if sys.argv[1]=='build':assemble(Path(sys.argv[2]),Path(sys.argv[3]))
    elif sys.argv[1]=='check':replay(Path(sys.argv[2]).resolve())
    else:raise ValueError('build or check required')
