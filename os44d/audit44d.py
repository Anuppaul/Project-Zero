"""Independent Linux x86-64 host verification of the signed parser and actual guest captures."""
import base64, ctypes as ct, io, mmap, hashlib, re
from PIL import Image
from application44d import program,document
from native44d import *
from sign44d import release,NAME
import components43u
from components43h import text


class Native:
    def __init__(self):
        package=release()[1][NAME]
        code=program()
        assert package[256:256+len(code)]==code
        engine=document()
        assert code.count(engine)==1
        print('PASS signed app',len(code),'document function including decoder',len(engine))
        self.code=mmap.mmap(-1,len(engine),prot=3)
        self.code.write(engine)
        address=ct.addressof(ct.c_char.from_buffer(self.code))
        protect=ct.CDLL(None).mprotect
        assert protect(ct.c_void_p(address),len(engine),5)==0
        self.fn=ct.CFUNCTYPE(ct.c_int,ct.c_void_p,ct.c_char_p,ct.c_uint,ct.c_uint)(address)
        self.mem=mmap.mmap(-1,SIZE+8192,prot=3)
        self.base=ct.addressof(ct.c_char.from_buffer(self.mem))+4096
        for offset in [-4096,SIZE]:assert protect(ct.c_void_p(self.base+offset),4096,0)==0

    def run(self,data,width=610):
        if isinstance(data,str):data=data.encode()
        return self.fn(self.base,data,len(data),width)

    def layout(self,data,width=610):
        result=self.run(data,width)
        assert result>0,result
        count=ct.c_uint.from_address(self.base+20).value
        assert 0<count<=512
        return [struct.unpack_from('<10I',self.mem,4096+LIST+i*128) for i in range(count)]


def boxes(n):
    sheet='''<style>body{color:black;padding:5px}.item{color:blue}
    p{color:navy} #first{color:#abc!important} #second{color:white}
    .item{color:#127a52} div{display:grid;gap:12px;grid-template-columns:1fr 2fr}
    .hidden{display:none}</style><body><div>
    <p id="first" style="color:red">A</p><p class="intro item">B</p></div>
    <p id="second" style="color:teal">C</p><p class="hidden">D</p></body>'''
    for width in (610,536):
        a,b,c=n.layout(sheet,width)
        first=(width-22)//3
        assert (a[1],a[3],b[1],b[3])==(5,first,17+first,width-22-first)
        assert (a[5],b[5],c[5])==(0xaabbcc,0x127a52,0x8080)
        assert a[2]==b[2] and c[2]>a[2]
    assert len(n.layout('<p style="width:80px">A river of words flows east.</p>'))>1
    assert n.layout('<p style="width:50%;padding:5px">abc</p>')[0][3]==295
    assert n.layout('<p style="text-align:right">abc</p>')[0][1]>500
    assert n.layout('<p style="text-align:center">abc</p>')[0][1] in range(250,301)
    for data in [b'<p>broken</div>',b'<img src="other.png">',b'<img src="data:image/png;base64,AA==">',
                 b'<p>\xe0\xa6</p>',b'<div>'*29+b'x'+b'</div>'*29,b'<p>x</p>'*513,b'a'*1048577]:
        assert n.run(data)<0
    print('PASS cascade, importance, class, ID, inline, hidden, alignment, width, grid reflow, wrapping and 7 rejections')


def codecs(n):
    def encode(fmt,payload):
        return b'<img src="data:image/'+fmt.lower().encode()+b';base64,'+base64.b64encode(payload)+b'">'
    count=0
    for fmt,mode in [('BMP','RGB'),('BMP','RGBA'),('PNG','RGB'),('PNG','L'),('PNG','RGBA'),('PNG','P'),('PNG','LA')]:
        for w,h in [(1,1),(73,49),(371,200)]:
            im=Image.new(mode,(w,h))
            colors=[((x*2+y)%256,(y*6+x)%256,(6*y+17*x)%256,(3*x+29*y)%256) for y in range(h) for x in range(w)]
            im.putdata([v[:len(mode)] if len(mode)>1 else v[0] for v in colors])
            if mode=='P':
                im.putpalette([i%256 for i in range(768)])
                im.info['transparency']=bytes(range(256))
            for level in ([0,6,9] if fmt=='PNG' else [0]):
                stream=io.BytesIO()
                im.save(stream,format=fmt,compress_level=level)
                payload=stream.getvalue()
                item,=n.layout(encode(fmt,payload))
                assert item[0]==3 and item[6:8]==(w,h)
                expected=Image.open(io.BytesIO(payload)).convert('RGBA').tobytes('raw','BGRA')
                assert ct.string_at(n.base+PIX,len(expected))==expected
                assert n.run(encode(fmt,payload[:-1]))<0
                count+=1
    source=(HERE/'pages/delta.html').read_bytes()
    image=base64.b64decode(source.split(b'base64,')[1].split(b'"')[0])
    assert n.layout(source)[9][6:8]==(360,220)
    assert ct.string_at(n.base+PIX,316800)==Image.open(io.BytesIO(image)).convert('RGBA').tobytes('raw','BGRA')
    corrupt=bytearray(image)
    corrupt[31]^=1
    assert n.run(encode('PNG',corrupt))<0
    print('PASS',count,'PNG/BMP reference comparisons and truncated inputs, delta artwork, rejected CRC error')


def screens():
    names={'owner':{'compact':'001-f','end':'003-end','journal':'Zero-Browser-R44-D','bengali':'005-2'},
           'book':{'menu':'menu'},'bad':{'refused':'refused'},'images':{'pixels':'pixels','narrow':'narrow'}}
    for group,items in names.items():
        log=(HERE/(group+'.log')).read_text().splitlines()
        for file,name in items.items():
            im=Image.open(HERE/(file+'.png')).convert('RGB')
            assert im.size==(1280,960)
            assert [s.split()[4] for s in log if s.startswith('SCREEN '+name+' ')]==[hashlib.sha256(im.tobytes()).hexdigest()]
    print('PASS eight saved QMP frames against recorded RGB digests')
    samples=0
    for name,x0,y0,width in [('pixels',6,34,610),('narrow',40,42,536)]:
        frame=Image.open(HERE/(name+'.png')).convert('RGB')
        left=(width-32)//3
        for start,w,alpha in [(10,left,True),(22+left,width-32-left,False)]:
            for y in range(160):
                sy=y*49//160
                for x in range(w):
                    sx=x*73//w
                    rgb=(sx*3%256,sy*7%256,(sx+sy)%256)
                    a=(sx*17+sy*2)%256 if alpha else 255
                    expected=tuple((u*a+v*(255-a)+127)//255 for u,v in zip(rgb,(20,37,54)))
                    observed=frame.getpixel((2*(x0+4+start+x),2*(y0+70+59+y)))
                    assert expected==observed,(name,x,y,expected,observed)
                    samples+=1
    print('PASS nearest-neighbour resampling and alpha blend',samples,'logical RGB pixels at two window sizes')


if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with profile():
        im,labels,_=components43u.build(131072)
        assert all(k in labels for k in ['document_leaves','image_leaves','staged_frame','ordinary_drop','document_readonly','document_frozen'])
    painter=view44d.surface()
    assert text(im,labels['sdk_pic']+len(records.CODE),len(painter))==painter
    print('PASS linked guest surface',len(painter),'and memory routes')
    engine=Native()
    boxes(engine)
    codecs(engine)
    screens()
