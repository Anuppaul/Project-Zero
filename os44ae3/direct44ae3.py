"""External QMP test of a direct TLS connection using a disposable private lab CA."""
import layout44ae3
from fixture44h import origin,patch
from session44ae3 import *
from native44g import previous
import secrets,sign44ae3,hashlib,sys,base64,io
from PIL import Image
from verify44e import type_in

def run(out):
    out.mkdir()
    page=Path(__file__).resolve().parents[1].joinpath('os44d/pages/delta.html').read_bytes()
    png=base64.b64decode(page.split(b'base64,')[1].split(b'"')[0])
    art=Image.open(io.BytesIO(png)).convert('RGBA')
    reference=art.tobytes('raw','BGRA')
    css=page.split(b'<style>')[1].split(b'</style>')[0]
    page=page.replace(b'<style>'+css+b'</style>',b'<link href="/theme.css" rel="stylesheet">')
    page=page.replace(b'<img src=',b'<img alt="The delta" src=')
    page=page.replace(b'data:image/png;base64,'+base64.b64encode(png),b'/delta.png')
    page=page.replace(b'</body>',b''.join(b'<p>Log entry %04d</p>'%k for k in range(650))+b'<h2>End of the delta</h2></body>')
    # Additional independent format samples follow the first viewport.
    photos={}
    for fmt,opts in [('JPEG',{'quality':84,'subsampling':0}),('WEBP',{'lossless':True})]:
        sample=Image.new('RGB',(37,25))
        sample.putdata([(x*4,y*5,x+y) for y in range(25) for x in range(37)])
        f=io.BytesIO()
        sample.save(f,fmt,**opts)
        photos[fmt]=f.getvalue()
    page=page.replace(b'<p>Log entry 0000',b"""<img src='/sample.jpg'><img src="/sample.webp"><p>Log entry 0000""")
    distance=secrets.randbelow(39)+10
    expected=b'River trail / %d km'%(distance*3+2)
    page=page.replace(b"At the water's edge",b'Trail pending').replace(b'<h2>Trail pending',b'<h2 id="river">Trail pending')
    page=page.replace(b'</body>',b'<script>const legs = 3;</script><script src="route.js"></script></body>')
    script=b'let distance = %d; distance = distance * legs + 2; document.getElementById("river").textContent = "River trail / " + distance + " km";'%distance
    assert expected not in page+script
    site={b'/route.js':(b'text/javascript',script),b'/':(b'text/html',page),b'/theme.css':(b'text/css',css),b'/delta.png':(b'image/png',png)}
    site.update({b'/sample.jpg':(b'image/jpeg',photos['JPEG']),b'/sample.webp':(b'image/webp',photos['WEBP']),
                 b'/off':(b'text/html',b'<body><img src="//images.test/a.png"></body>'),
                 b'/mime':(b'text/html',b'<body><script src="/theme.css"></script></body>')})
    with origin(site) as (port,requests):
        test_release=sign44ae3.verify(sign44ae3.issue())
        print('Disposable signed package and private test issuer. No public origin claim.')
        with patch.object(sign44ae3,'release',lambda:test_release),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                assert type_in(b,'wrong.test')[3]==7 and not requests
                print('PASS mismatched DNS name blocked before HTTP')
                state=type_in(b,'atlas.test')
                print('Direct result',state)
                b.capture('atlas')
                assert state[3]==10 and len(requests)==6
                assert [req.split(b' ')[1] for _,_,req in requests]==[b'/',b'/theme.css',b'/delta.png',b'/sample.jpg',b'/sample.webp',b'/route.js']
                assert all(ver=='TLSv1.3' and suite=='TLS_AES_128_GCM_SHA256' and b'Host: atlas.test\r\n' in req for ver,suite,req in requests)
                ver,suite,req=requests[0]
                assert ver=='TLSv1.3' and suite=='TLS_AES_128_GCM_SHA256'
                assert req.startswith(b'GET / HTTP/1.1\r\nHost: atlas.test\r\n')
                assert b.fields(0x540,'64s')[0].split(b'\0')[0]==b'https://atlas.test/'
                base=x.p+previous.PHYSICAL
                print('Rows',b.web()[7],'commands',x.u(previous.PHYSICAL+0x1b0))
                assert b.web()[7]>480 and 650<x.u(previous.PHYSICAL+0x1b0)<=1024
                doc=x.g.memory(base+previous.SOURCE,b.fields(0x3d4,'I')[0])
                assert expected in doc and b'Trail pending' not in doc and css in doc and base64.b64encode(png) in doc
                assert b'<script' not in doc and b'<link ' not in doc
                print('PASS full document, external CSS, PNG and inline + remote JS',distance,expected,len(doc),hashlib.sha256(doc).hexdigest())
                for i,(fmt,data) in enumerate(photos.items()):
                    assert base64.b64encode(data) in doc
                    ref=Image.open(io.BytesIO(data)).convert('RGBA').tobytes('raw','BGRA')
                    pixels=x.g.memory(base+previous.PIX+len(reference)+i*len(ref),len(ref))
                    assert x.g.memory(x.p+previous.FROZEN+65536+len(reference)+i*len(ref),len(ref))==pixels
                    delta=max(abs(a-b) for a,b in zip(ref,pixels,strict=True))
                    assert delta<=(0 if fmt=='WEBP' else 4)
                    print('PASS remote',fmt,'max channel difference',delta)
                for name,x0,y0 in [('atlas',6,34),('compact',40,42)]:
                    if name=='compact':
                        assert b.key('f')[3]==10 and len(requests)==6
                        b.capture(name)
                    cmds=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    assert b'Delta Atlas' in cmds and expected in cmds
                    assert struct.pack('<I',0xf9f1e1) in cmds
                    assert x.g.memory(base+previous.PIX,len(reference))==reference
                    assert x.g.memory(x.p+previous.FROZEN+65536,len(reference))==reference
                    image=Image.open(out/(name+'.png')).convert('RGB')
                    checks=0
                    for i in range(0,len(cmds),128):
                        kind,left,top,w,height,off=struct.unpack_from('<6I',cmds,i)
                        if kind!=3:continue
                        for y in range(12,height-12):
                            for xx in range(12,w-12):
                                pixel=art.getpixel((xx*art.width//w,y*art.height//height))[:3]
                                point=((x0+4+left+xx)*2,(y0+70+top+y)*2)
                                assert image.getpixel(point)==pixel,(point,image.getpixel(point),pixel)
                                checks+=1
                    assert checks>1000
                    print('PASS',name,'full decoded atlas, frozen pixels and',checks,'frame samples')
                for key,top in [('pgdn',11),('down',12),('up',11),('pgup',0),('end',b.web()[7]-11),('home',0)]:
                    view=b.key(key)
                    assert view[3]==10 and view[6]==top and 0<view[15]<=512,(key,view)
                    print('PASS scroll',key,top)
                    if key=='end':
                        cmds=x.g.memory(x.p+previous.FROZEN,view[15]*128)
                        assert b'Log entry 0649' in cmds and b'End of the delta' in cmds and b'Delta Atlas' not in cmds
                        b.capture('end')
                    if key=='home':
                        b.capture('home')
                        assert (out/'compact.png').read_bytes()==(out/'home.png').read_bytes()
                assert len(requests)==6
                print('PASS last two nodes, identical return to top and no re-fetch')
                assert type_in(b,'atlas.test/off')[3]==7 and len(requests)==7
                print('PASS off-origin resource refused before request')
                assert type_in(b,'atlas.test/mime')[3]==7
                assert [req.split()[1] for _,_,req in requests[7:]]==[b'/mime',b'/theme.css']
                print('PASS CSS response rejected for a script')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS direct private TLS lab, reflow, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
