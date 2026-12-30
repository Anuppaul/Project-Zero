"""Literal Linux AMD64 widget components. Python only packs and relocates bytes."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from r30db.build import table,prior,link,Image,imm,sha
def focus():
    # enabled mask, current index, direction 0=next 1=previous
    a=Image();h,j,L=a.h,a.rel,a.label
    h('83fe20');j('0f83','bad');h('83fa01');j('0f87','bad')
    h('0fa3f7');j('0f83','bad')
    h('89f0 b901000000 85d2');j('0f84','step');h('f7d9')
    L('step');h('01c8 83e01f 0fa3c7');j('0f83','step');h('c3')
    L('bad');h('48c7c0eaffffff c3')
    return a.finish()
def palette():
    # Two packed RGBX palettes, caller selects one. Validate before copying.
    a=Image();h,j,L=a.h,a.rel,a.label
    for test,cc in [('4885ff','84'),('4885d2','84'),('83fe01','87'),('4883f908','85'),
                    ('488d4740 4839f8','82'),('488d4220 4839d0','82')]:
        h(test);j('0f'+cc,'bad')
    h('89f6 c1e605 4801fe b908000000')
    L('check');h('807c8eff00');j('0f85','bad');h('ffc9');j('0f85','check')
    h('f30f6f06 f30f6f4e10 f30f7f02 f30f7f4a10 b808000000 c3')
    L('bad');h('48c7c0eaffffff c3')
    return a.finish()
def label(doc,raster):
    # surface, count, 48-byte raster cmd, UTF-8 bytes, n, shape context
    a=Image();h,j,L=a.h,a.rel,a.label
    for test,cc in [('4885d2','84'),('4885c9','84'),('4d85c9','84'),('4d85c0','84'),
                    ('4981f800010000','87'),('4a8d0401 4839c8','82')]:
        h(test);j('0f'+cc,'bad')
    h('4c89c0')
    L('check');h('807c01ff0a');j('0f84','bad');h('48ffc8');j('0f85','check')
    h('4154 4155 4156 4989fc 4989f5 4989d6 4881ec00480000')
    h('4889cf 4c89c6 4c89ca b920000000 4989e0 41b900030000');j('e8','doc')
    h('4885c0');j('0f88','done')
    h('4c89e7 4c89ee 4c89f2 b930000000 4989e0 4989c1');j('e8','raster')
    L('done');h('4881c400480000 415e 415d 415c c3')
    L('bad');h('48c7c0eaffffff c3')
    L('doc');a.b.extend(doc);L('raster');a.b.extend(raster)
    return a.finish()
def route(mapper):
    # keysym, X modifiers, role (0 input 1 action)
    a=Image();h,j,L=a.h,a.rel,a.label
    h('83fa01');j('0f87','bad')
    h('81ff09ff0000');j('0f84','tab')
    h('81ff20fe0000');j('0f84','prev')
    h('85d2');j('0f84','text')
    for k in (32,0xff0d,0xff8d):
        h('81ff'+imm(k));j('0f84','activate')
    h('31c0 c3')
    L('tab');h('40f6c601');j('0f85','prev')
    for name,v in [('next',1),('prev',2),('activate',3),('bad',22)]:
        L(name);h('48c7c0'+imm(2**32-v)+' c3')
    L('text');a.b.extend(mapper)
    return a.finish()
if __name__=='__main__':
    import window
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    t=table();base=prior.catalog(t)
    assert base==(ROOT/'r30db/fixtures/charts.pzc').read_bytes()
    b={i:data for i,v,data,al,k in t}
    for i,data in enumerate([focus(),palette(),label(b[181],b[182]),route(b[185])],213):
        t.append((i,1,data,16,0))
        (out/f'{i}.bin').write_bytes(data)
        (out/f'{i}.hex').write_text(data.hex()+'\n')
    cat=prior.catalog(t);(out/'forms.pzc').write_bytes(cat)
    print(len(cat),sha(cat).hex())
    link(out,t,cat,window.code,'form-window')
