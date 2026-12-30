"""R30-D-D native integration. Only byte layout and SDK packaging here."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from r30db.build import table,prior,link,Image,imm,sha
from r30dc.build import focus,palette,label,route

def scale():
    # Signed i32 coordinate, u32 display length, u32 design length
    a=Image();h,j,L=a.h,a.rel,a.label
    for check in ('8d46ff 3dfeff0000','8d42ff 3dff030000'):
        h(check);j('0f87','bad')
    h('31c0 85ff');j('0f88','done')
    h('89d0 39f7');j('0f83','done')
    h('0fafc7 31d2 f7f6')
    L('done');h('c3')
    L('bad');h('48c7c0eaffffff c3')
    return a.finish()

def recolor():
    # Snapshot the active palette, then map only ID 210 control colors.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,cc in [('4885ff','84'),('4885d2','84'),('4883f908','85'),
                  ('488d46ff 483dffff0f00','87'),('488d04b7 4839f8','82'),('488d4220 4839d0','82')]:
        h(op);j('0f'+cc,'bad')
    L('check');h('807c8aff00');j('0f85','bad');h('ffc9');j('0f85','check')
    h('4883ec20 f30f6f02 f30f6f4a10 f30f7f0424 f30f7f4c2410 4889f1')
    L('px');h('8b448ffc')
    for index,(c,slot) in enumerate([(0xfffaf7,1),(0xd0d8e2,6),(0xa075ad,4),(0xdae8f3,6),
        (0xe0a0b8,5),(0x986288,4),(0xc8c8c8,2),(0xa8a8a8,7),(0xb877aa,4),(0xeeeeee,6),(0xffffff,1)]):
        h('3d'+imm(c));j('0f85',str(index))
        h('8b4424%02x 89448ffc'%(slot*4));j('e9','next');L(str(index))
    L('next');h('ffc9');j('0f85','px');h('4889f0 4883c420 c3')
    L('bad');h('48c7c0eaffffff c3')
    return a.finish()

if __name__=='__main__':
    import window
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    t=table();b={i:data for i,_,data,_,_ in t}
    for i,data in enumerate([focus(),palette(),label(b[181],b[182]),route(b[185])],213):
        t.append((i,1,data,16,0))
    assert prior.catalog(t)==(ROOT/'r30dc/fixtures/forms.pzc').read_bytes()
    for i,data in enumerate([scale(),recolor()],217):
        t.append((i,1,data,16,0))
        (out/f'{i}.bin').write_bytes(data)
        (out/f'{i}.hex').write_text(data.hex()+'\n')
    cat=prior.catalog(t);(out/'controls.pzc').write_bytes(cat)
    print(len(cat),sha(cat).hex())
    link(out,t,cat,window.code,'controls-window')
