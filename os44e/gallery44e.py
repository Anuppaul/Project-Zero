"""External codec inputs and pixel checks against guest memory and QMP captures."""
from session44e import *
from audit44e import encode,tag,prev,base64,Image,io,ct,native,PIX,hashlib
from native44e import PHYSICAL,FROZEN,CAP
import sys
def inputs():
    source=(prev.HERE/'pages/delta.html').read_bytes()
    art=Image.open(io.BytesIO(base64.b64decode(source.split(b'base64,')[1].split(b'"')[0]))).convert('RGB')
    vector=art.resize((180,110))
    jpg=encode(vector,'JPEG',quality=92,subsampling=0)
    webp=encode(vector,'WEBP',lossless=True,method=6)
    page=(b'<style>body{background:#f6f4ef;padding:16px;color:#103f48}h1{margin-bottom:14px}'
          b'div{display:grid;grid-template-columns:repeat(2,1fr);gap:14px}img{border-radius:9px}'
          b'h3{margin-top:12px}p{color:#437776}</style><body><h1>Delta Atlas / Image study</h1>'
          b'<div><article>'+tag('jpeg',jpg)+b'<h3>Baseline JPEG</h3><p>4:4:4 / 180 x 110</p></article>'
          b'<article>'+tag('webp',webp)+b'<h3>Lossless WebP</h3><p>VP8L / 180 x 110</p></article></div></body>')
    return page,vector,jpg

def run(out):
    out.mkdir()
    page,vector,jpg=inputs()
    n=native()
    commands=n.layout(page)
    block=180*110*4
    bgra=ct.string_at(n.base+PIX,block*2)
    assert bgra[block:]==vector.convert('RGBA').tobytes('raw','BGRA')
    ref=Image.open(io.BytesIO(jpg)).convert('RGBA').tobytes('raw','BGRA')
    assert max(abs(x-y) for x,y in zip(ref,bgra[:block]))<=4
    print('PASS source',len(page),hashlib.sha256(page).hexdigest(),'BGRA',hashlib.sha256(bgra).hexdigest())
    with machine({'images.html':page}) as (m,pkg,medium,o):
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            b.key('o')
            x.wait(lambda:rig.ui(x)[0]==2,'picker')
            x.key('v')
            x.key('o')
            x.wait(lambda:b.disk()[5] or b.web()[3],'result',120)
            assert b.web()[8]==1 and b.web()[15]==len(commands),b.web()
            for label,width,x0,y0 in [('gallery',610,6,34),('compact',536,40,42)]:
                if width==536:assert b.key('f')[8]==1
                b.capture(label)
                assert x.g.memory(x.p+PHYSICAL+PIX,2*block)==bgra
                assert x.g.memory(x.p+FROZEN+65536,2*block)==bgra
                shot=Image.open(out/(label+'.png')).convert('RGB')
                count=0
                for kind,left,top,w,height,off,*_ in n.layout(page,width):
                    if kind!=3:continue
                    for y in range(10,height-10):
                        for xx in range(10,w-10):
                            i=off+4*((y*110//height)*180+xx*180//w)
                            expected=tuple(bgra[i:i+3][::-1])
                            pt=((x0+4+left+xx)*2,(y0+70+top+y)*2)
                            assert shot.getpixel(pt)==expected,(pt,shot.getpixel(pt),expected)
                            count+=1
                assert count>40000
                print('PASS JPEG and WebP, private and RO copies, interior samples',label,count)
            x.key('f9');x.key('x')
            x.wait(lambda:not x.u(files.SLOT) and b.web()[3]==4,'revocation')
            x.key('tab');x.key('ret')
            b.capture('revoked')
            assert not any(x.g.memory(x.p+PHYSICAL+PIX,CAP))
            assert not any(x.g.memory(x.p+FROZEN+65536,CAP))
            close(x);catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest()
        print('PASS image grant revoked, pixels cleared, PZFS, catalog and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
