"""External catalog layout. Native SDK and Core perform all linking and inspection."""
from pathlib import Path
import sys,struct,subprocess as sp
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'r30q'))
import test_legacy as legacy
from build import records,pinned,sha,append,CORE,SDK
from shape import document,raster
from font_layout import tables,kerning,Context
import clients
PIN='91206a80e095ed5470e00e6614a7751cf58aa7bb8b9d2d546f16aae1ae199898'
APPS={'text-shape':clients.shape,'text-ink':clients.ink}
def build(kit,dest):
    sdk,core=kit/'bin/pz-sdk-expanded',kit/'bin/pz-core'
    pinned(sdk,SDK);pinned(core,CORE)
    cat=pinned(kit/'catalogs/expanded.pzc',PIN)
    old=records(cat)
    index,vectors,palette,atlas=tables(old[177][2],old[178][2])
    code=document(old[181][2],index,vectors,palette,kerning(Context()))
    ink=raster(old[182][2],len(atlas))
    assert len(atlas)==447073
    cat=append(cat,290,code)
    cat=bytearray(append(cat,291,atlas))
    struct.pack_into('<I',cat,24+171*56+16,1)
    cat=append(bytes(cat),292,ink)
    rows=records(cat)
    assert list(rows.values())[:-3]==list(old.values()) and rows[291][4]==1
    print('Catalog',len(rows),len(cat),sha(cat).hex())
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'expanded.pzc').write_bytes(cat)
    for name,fn in APPS.items():
        packet=legacy.packet(cat,list(rows.values()),fn)
        p=sp.run([sdk,sha(cat).hex()],input=packet,capture_output=True,timeout=15)
        assert p.returncode==0 and not p.stderr,(name,p.returncode,p.stderr,len(p.stdout))
        image=p.stdout
        legacy.check_elf(image)
        sp.run([core,'inspect'],input=image,capture_output=True,check=True,timeout=5)
        path=dest/name
        path.write_bytes(image)
        path.chmod(0o755)
        print(name,len(image),sha(image).hex())
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
