"""Append to the exact R30-K catalog. Pack and link via the native SDK."""
from pathlib import Path
import importlib,struct,sys,tempfile
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(HERE),str(ROOT),str(ROOT/'r30gk')]
from r30db.build import prior,link,sha
PIN='e65248a95b819b4f502dbc2a933c3988a71d4201bca203f7f005a4f9c0d5750d'
groups={'database':247,'workers':257,'media':267,'display':277,'textinput':287}
def entries():
    base=(ROOT/'r30gk/fixtures/extended.pzc').read_bytes()
    assert sha(base).hex()==PIN
    table=[];off=24+152*56
    for n in range(152):
        k,v,size,align,kind,res=struct.unpack_from('<6I',base,24+n*56)
        data=base[off:off+size];off+=size
        table.append((k,v,data,align,kind))
    assert prior.catalog(table)==base
    return table

def package(out,names):
    out.mkdir(parents=True,exist_ok=True)
    t=entries()
    modules=[]
    for name in names:
        module=importlib.import_module(name);modules.append(module)
        for k,b in module.records(t):
            assert groups[name]<=k<groups[name]+10 and k>t[-1][0] and len(b)
            (out/f'{k}.bin').write_bytes(b)
            (out/f'{k}.hex').write_text(b.hex()+'\n')
            t.append((k,1,b,16,0))
    c=prior.catalog(t)
    (out/'expanded.pzc').write_bytes(c)
    print('catalog',len(t),len(c),sha(c).hex())
    if "textinput" in names and "media" in names:
        import card
        modules.append(card)
    with tempfile.TemporaryDirectory(dir=out.parent) as d:
        stage=Path(d)/'stage';stage.mkdir()
        for module in modules:
            link(stage,t,c,module.code,module.name)
            (stage/module.name).replace(out/module.name)
if __name__=='__main__':package(Path(sys.argv[1]),sys.argv[2:] or list(groups))
