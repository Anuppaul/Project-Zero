"""R30-F native integration. Only byte layout and SDK packaging here."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from r30db.build import table,prior,link,Image,imm,sha
from r30dc.build import focus,palette,label,route
from r30dd.build import scale,recolor
from r30e.build import grid,choice,hit

def layout():
    # width, height, index, output rect. Center the rows below a 72px heading.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,cc in [('8d8710ffffff 3d10020000','87'),('8d86c0feffff 3dc0010000','87'),('83fa03','87'),('4885c9','84'),('488d4110 4839c8','82')]:
        h(op);j('0f'+cc,'bad')
    h('4189d0 41b901000000 81ff90010000');j('0f82','cols')
    h('41d1e1 81ffc0020000');j('0f82','cols');h('41d1e1')
    L('cols');h('8d47e8 31d2 41f7f1 8d50f4 895108 4189c2 4489c0 31d2 41f7f1')
    h('410fafd2 83c212 8911 4189c0 b804000000 31d2 41f7f1 4189c2')
    h('8d46b8 31d2 41f7f2 8d50f4 89510c 410fafc0 83c04e 894104 4489c8 c3')
    L('bad');h('48c7c0eaffffff c3');return a.finish()

def move():
    # index, columns, direction 0..3
    a=Image();h,j,L=a.h,a.rel,a.label
    h('83ff03');j('0f87','bad')
    for n in (1,2,4):h('83fe%02x'%n);j('0f84','valid')
    L('bad');h('48c7c0eaffffff c3')
    L('valid');h('89f8 8d4eff 21cf 85d2');j('0f84','left')
    h('83fa01');j('0f84','right');h('83fa02');j('0f84','up')
    h('83fa03');j('0f85','bad');h('8d1430 83fa04 0f42c2 c3')
    L('left');h('85ff');j('0f84','done');h('ffc8 c3')
    L('right');h('39cf');j('0f84','done');h('ffc0 c3')
    L('up');h('89c2 29f2 0f43c2')
    L('done');h('c3');return a.finish()

def semantics():
    # checked mask, focus, node. AT-SPI low and high state words.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op in ['83ff0f','83fe03','83fa03']:
        h(op);j('0f87','bad')
    h('48b80009004300020000 0fa3d7');j('0f83','off');h('4883c810')
    L('off');h('39d6');j('0f85','done');h('480d00100000')
    L('done');h('c3')
    L('bad');h('48c7c0eaffffff c3');return a.finish()
if __name__=='__main__':
    import window
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    t=table();b={i:data for i,_,data,_,_ in t}
    for i,data in enumerate([focus(),palette(),label(b[181],b[182]),route(b[185])],213):
        t.append((i,1,data,16,0))
    assert prior.catalog(t)==(ROOT/'r30dc/fixtures/forms.pzc').read_bytes()
    for i,data in enumerate([scale(),recolor()],217):
        t.append((i,1,data,16,0))
    assert prior.catalog(t)==(ROOT/'r30dd/fixtures/controls.pzc').read_bytes()
    for i,data in enumerate([grid(),choice(),hit()],219):
        t.append((i,1,data,16,0))
    assert prior.catalog(t)==(ROOT/'r30e/fixtures/navigation.pzc').read_bytes()
    for i,data in enumerate([layout(),move(),semantics()],222):
        t.append((i,1,data,16,0))
        (out/f'{i}.bin').write_bytes(data)
        (out/f'{i}.hex').write_text(data.hex()+'\n')
    cat=prior.catalog(t);(out/'responsive.pzc').write_bytes(cat)
    print(len(cat),sha(cat).hex())
    link(out,t,cat,window.code,'preferences-window')
