"""External QMP test of a direct TLS connection using a disposable private lab CA."""
from fixture44g import origin,patch
from session44g import *
from native44g import previous
import sign44g,hashlib,sys,base64,io
from PIL import Image
from verify44e import type_in

def run(out):
    out.mkdir()
    page=Path(__file__).resolve().parents[1].joinpath('os44d/pages/delta.html').read_bytes()
    png=base64.b64decode(page.split(b'base64,')[1].split(b'"')[0])
    art=Image.open(io.BytesIO(png)).convert('RGBA')
    reference=art.tobytes('raw','BGRA')
    with origin(page) as (port,requests):
        test_release=sign44g.verify(sign44g.issue())
        print('Disposable signed package and private test issuer. No public origin claim.')
        with patch.object(sign44g,'release',lambda:test_release),machine({}) as (m,pkg,medium,o):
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
                assert state[3]==10 and len(requests)==1
                ver,suite,req=requests[0]
                assert ver=='TLSv1.3' and suite=='TLS_AES_128_GCM_SHA256'
                assert req.startswith(b'GET / HTTP/1.1\r\nHost: atlas.test\r\n')
                assert b.fields(0x540,'64s')[0].split(b'\0')[0]==b'https://atlas.test/'
                base=x.p+previous.PHYSICAL
                assert x.g.memory(base+previous.SOURCE,len(page))==page
                print('PASS direct HTTP document matches origin',len(page),hashlib.sha256(page).hexdigest())
                for name,x0,y0 in [('atlas',6,34),('compact',40,42)]:
                    if name=='compact':
                        assert b.key('f')[3]==10 and len(requests)==1
                        b.capture(name)
                    cmds=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                    assert b'Delta Atlas' in cmds
                    assert x.g.memory(base+previous.PIX,len(reference))==reference
                    assert x.g.memory(x.p+previous.FROZEN+65536,len(reference))==reference
                    image=Image.open(out/(name+'.png')).convert('RGB')
                    checks=0
                    for i in range(0,len(cmds),128):
                        kind,left,top,w,height,off=struct.unpack_from('<6I',cmds,i)
                        if kind!=3:continue
                        for y in range(12,height-12):
                            for xx in range(12,w-12):
                                expected=art.getpixel((xx*art.width//w,y*art.height//height))[:3]
                                point=((x0+4+left+xx)*2,(y0+70+top+y)*2)
                                assert image.getpixel(point)==expected,(point,image.getpixel(point),expected)
                                checks+=1
                    assert checks>1000
                    print('PASS',name,'full decoded atlas, frozen pixels and',checks,'frame samples')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS direct private TLS lab, reflow, media and TPM')
if __name__=='__main__':run(Path(sys.argv[1]))
