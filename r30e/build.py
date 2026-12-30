"""R30-D-D native integration. Only byte layout and SDK packaging here."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from r30db.build import table,prior,link,Image,imm,sha
from r30dc.build import focus,palette,label,route
from r30dd.build import scale,recolor

def grid():
    # RDI state, ESI operation, EDX row, ECX column. Stage all changes.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,cond in [('4885ff','84'),('488d4718 4839f8','82'),('448b07 418d40ff 3dffff0000','87'),
                    ('448b4f04 418d41ff 4439c0','83'),('8b4708 ffc8 3dff000000','87'),
                    ('448b570c 4539c2','83'),('448b5f10 44395f08','86'),
                    ('8b4714 4439d0','87'),('4189c0 4501c8 443907','82'),('4539c2','83')]:
        h(op);j('0f'+cond,'bad')
    h('448b07 83fe09');j('0f84','pick')
    h('09ca');j('0f85','bad')
    for i,name in enumerate(['save','up','down','left','right','home','end','pgup','pgdn','pick','scrollup','scrolldown']):
        h('83fe%02x'%i);j('0f84',name)
    L('bad');h('48c7c0eaffffff c3')
    def end():j('e9','reveal')
    L('pick');h('4439ca');j('0f83','bad');h('3b4f08');j('0f83','bad');h('448d1410 4189cb');end()
    L('up');h('4585d2');j('0f84','save');h('41ffca');end()
    L('down');h('41ffc2');j('e9','clamp')
    L('left');h('4585db');j('0f84','save');h('41ffcb');end()
    L('right');h('41ffc3 44395f08');j('0f87','reveal');h('41ffcb');end()
    L('home');h('4531d2');end()
    L('pgup');h('4529ca');j('0f82','home');end()
    L('pgdn');h('4501ca')
    L('clamp');h('4539c2');j('0f82','reveal')
    L('end');h('458d50ff');end()
    L('scrollup');h('85c0');j('0f84','save');h('ffc8 428d1408 4139d2');j('0f82','save');h('41ffca');j('e9','save')
    L('scrolldown');h('428d1408 4439c2');j('0f83','save');h('ffc0 4139c2 440f42d0');j('e9','save')
    L('reveal');h('4439d0 410f47c2 428d1408 4139d2');j('0f82','save')
    h('418d4201 4429c8')
    L('save');h('4489570c 44895f10 894714 4489d0 c3')
    return a.finish()

def choice():
    # count, committed, open, cursor. No writes on invalid calls.
    a=Image();h,j,L=a.h,a.rel,a.label
    for op,cond in [('4885ff','84'),('488d4710 4839f8','82'),('8b0f 8d41ff 3dff000000','87'),
                    ('394f04','83'),('837f0801','87'),('8b470c 39c8','83')]:
        h(op);j('0f'+cond,'bad')
    h('837f0800');j('0f85','open')
    h('3b4704');j('0f85','bad');h('83fe06');j('0f84','pick')
    h('85d2');j('0f85','bad');h('83fe01');j('0f85','bad')
    h('c7470801000000 31c0 c3')
    L('open');h('83fe06');j('0f84','pick');h('85d2');j('0f85','bad')
    for i,name in enumerate(['prev','next','accept','cancel'],2):
        h('83fe%02x'%i);j('0f84',name)
    L('bad');h('48c7c0eaffffff c3')
    L('prev');h('85c0 0f44c1 ffc8');j('e9','save')
    L('next');h('ffc0 39c8');j('0f82','save');h('31c0')
    L('save');h('89470c 31c0 c3')
    L('cancel');h('8b4704 89470c c7470800000000 31c0 c3')
    L('pick');h('39ca');j('0f83','bad');h('89d0')
    L('accept');h('894704 89470c c7470800000000 ffc0 c3')
    return a.finish()

def hit():
    # x,y, origin x,y, cell width,height packed in R8D, cols,rows packed in R9D
    a=Image();h,j,L=a.h,a.rel,a.label
    h('450fb7d0 41c1e810 450fb7d9 41c1e910')
    for check in ('4585d2','4585c0','4585db','4585c9'):
        h(check);j('0f84','bad')
    h('29d7');j('0f82','miss');h('29ce');j('0f82','miss')
    h('89f8 31d2 41f7f2 4439d8');j('0f83','miss')
    h('89c1 89f0 31d2 41f7f0 4439c8');j('0f83','miss')
    h('c1e010 09c8 c3')
    L('miss');h('48c7c0ffffffff c3')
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
    assert prior.catalog(t)==(ROOT/'r30dd/fixtures/controls.pzc').read_bytes()
    for i,data in enumerate([grid(),choice(),hit()],219):
        t.append((i,1,data,16,0))
        (out/f'{i}.bin').write_bytes(data)
        (out/f'{i}.hex').write_text(data.hex()+'\n')
    cat=prior.catalog(t);(out/'navigation.pzc').write_bytes(cat)
    print(len(cat),sha(cat).hex())
    link(out,t,cat,window.code,'navigation-window')
