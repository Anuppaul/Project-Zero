"""Independent reference decodes and geometry assertions against the signed code."""
from application44e import *
from audit44d import boxes,codecs,ct,io,Image,base64
import audit44d,sign44e
from PIL import ImageChops,ImageStat
import hashlib,time,statistics

def native():
    with patch.object(audit44d,'release',sign44e.release),patch.object(audit44d,'program',program),patch.object(audit44d,'document',document):
        return audit44d.Native()
def geometry(n):
    def run(css,styles=['','','']):
        return [(c[1],c[2],c[3]) for c in n.layout('<div style="'+css+'">'+''.join(
                '<p style="'+st+'">X</p>' for st in styles)+'</div>',610)]
    assert run('display:grid;grid-template-columns:1fr 2fr 1fr;gap:9px')==[(0,0,148),(157,0,296),(462,0,148)]
    assert run('display:grid;grid-template-columns:repeat(2,1fr);column-gap:10px;row-gap:8px')==[(0,0,300),(310,0,300),(0,32,300)]
    assert run('display:flex;gap:5px;flex-direction:row-reverse')==[(410,0,200),(205,0,200),(0,0,200)]
    assert run('display:flex;gap:5px;flex-direction:column')==[(0,0,610),(0,29,610),(0,58,610)]
    assert run('display:flex;gap:5px',['flex:1','flex-grow:2','flex:1'])==[(0,0,150),(155,0,300),(460,0,150)]
    assert run('display:flex;gap:12px;flex-wrap:wrap',['flex-basis:220px']*3)==[(0,0,220),(232,0,220),(0,36,220)]
    assert run('display:flex;gap:5px',['width:400px']*3)==[(0,0,200),(205,0,200),(410,0,200)]
    for how,first,step in [('center',155,100),('flex-start',0,100),('flex-end',310,100),('space-between',0,255),('space-around',51,203),('space-evenly',77,177)]:
        assert run('display:flex;justify-content:'+how,['width:100px']*3)==[(first+i*step,0,100) for i in range(3)]
    assert run('display:flex;gap:10px',['width:100px;flex-grow:1','width:100px;flex-grow:3'])==[(0,0,200),(210,0,400)]
    assert run('display:block',['max-width:110px;min-height:80px',''])==[(0,0,110),(0,80,610)]
    assert run('display:grid;grid-template-columns:110px 1fr 2fr;align-items:center;gap:10px',['','height:60px',''])==[(0,18,110),(120,0,160),(290,18,320)]
    assert run('display:flex;align-items:flex-end;gap:5px',['','height:60px',''])==[(0,36,200),(205,0,200),(410,36,200)]
    print('PASS 17 placement checks including repeat, unequal tracks, separate gaps, grow, shrink, wrap, reverse, column and distribution')

def encode(im,fmt,**settings):
    out=io.BytesIO()
    im.save(out,format=fmt,**settings)
    return out.getvalue()
def tag(fmt,data):
    return b'<img src="data:image/'+fmt.lower().encode()+b';base64,'+base64.b64encode(data)+b'">'
def compare(n):
    errors=[]
    for fmt,opts in [('JPEG',{'quality':84,'subsampling':i}) for i in range(3)]+[('WEBP',{'lossless':True})]:
        total=0
        for w,h in [(1,1),(8,8),(37,25),(180,110)]:
            for k in range(5 if fmt=='WEBP' else 2):
                im=Image.new('RGB',(w,h))
                im.putdata([[(45,46,79),(x*4%256,y*5%256,(x+y)%256),((x//10)%2*210,(y//10)%2*190,67),
                            (x%2*200,y%2*200,24),((x*x+y*23)%256,(y*127+x)%256,(x*177-y)%256)][k]
                            for y in range(h) for x in range(w)])
                if k==0 and fmt=='JPEG':im=im.convert('L')
                data=encode(im,fmt,**opts)
                reference=Image.open(io.BytesIO(data)).convert('RGBA')
                cmd,=n.layout(tag(fmt,data))
                assert cmd[0]==3 and cmd[6:8]==(w,h)
                actual=Image.frombytes('RGBA',(w,h),ct.string_at(n.base+PIX,w*h*4),'raw','BGRA')
                if fmt=='WEBP':
                    assert actual.tobytes()==reference.tobytes()
                else:
                    diff=ImageChops.difference(actual,reference)
                    mean=ImageStat.Stat(diff).mean
                    assert max(mean)<4 and max(c[1] for c in diff.getextrema())<85
                    errors.append(max(mean))
                assert n.run(tag(fmt,data[:-1]))<0
                total+=1
        print('PASS',fmt,opts,total,'reference comparisons plus truncations')
    assert n.run(tag('JPEG',encode(im,'JPEG',progressive=True)))<0
    assert n.run(tag('WEBP',encode(im,'WEBP',lossless=False)))<0
    print('PASS progressive JPEG and lossy WebP refused. Worst channel mean absolute error for JPEG',round(max(errors),4))
def bench(n):
    for name in ['river','delta']:
        src=(prev.HERE/'pages'/(name+'.html')).read_bytes()
        samples=[]
        for _ in range(51):
            t=time.perf_counter_ns()
            assert n.run(src)>0
            samples.append((time.perf_counter_ns()-t)/1e6)
        print('Host native layout ms',name,'median',round(statistics.median(samples),4),'max',round(max(samples),4))
if __name__=='__main__':
    assert __debug__
    n=native()
    boxes(n)
    geometry(n)
    codecs(n)
    compare(n)
    bench(n)
