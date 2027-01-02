"""Replay a real top-level redirect and revalidate a saved API reply across reboot."""
from profile44ae2 import *
from durable44ae2 import DISK,LOCAL,SIZE
from status44ae2 import reply,desk

def expected(gen,path=b"/station",values=None):
    bank=bytearray(98304)
    struct.pack_into('<8sQ',bank,0,b'PZSTORE3',gen)
    if gen%2:
        row=bytearray(SIZE)
        fields=values or [b'OK',b'text/plain',b'6',b'no-cache',None,None,None,None,b'"Map-9"',None,b'Howrah']
        struct.pack_into('<4s32s64s11H',row,0,b'ZC01',b'atlas.test',path,*[0 if f is None else len(f)+1 for f in fields])
        payload=b''.join(f for f in fields if f)
        row[124:124+len(payload)]=payload
        bank[DISK-LOCAL:-32]=row
    bank[-32:]=hashlib.sha256(bank[:-32]).digest()
    return bank

def run(out):
    out.mkdir()
    print('Disposable signed build for a private direct TLS origin')
    def station(peer):
        if len(requests)==4:reply(b'200 OK',b'Howrah',b'Cache-Control: no-cache\r\nETag: "Map-9"\r\n')(peer)
        else:reply(b'304 Not Modified',fields=b'ETag: "Map-9"\r\n',mime=None)(peer)
    page=desk(b'River guide',[b'Station',b'Status'],b'''
async function go(){
 const a=await fetch("/station");const place=await a.text();
 document.getElementById("Station").textContent=place;
 document.getElementById("Status").textContent=a.status+" "+a.statusText;
}
go();''')
    site={b'/start':reply(b'302 Found',fields=b'Location: /route/home\r\n',mime=None),
          b'/route/home':reply(b'308 Permanent Redirect',b'Ignore',b'Location: map\r\n',b'text/html'),
          b'/route/map':(b'text/html',page),b'/station':station}
    with twin(site) as (_,requests):
        signed=sign44ae2.verify(sign44ae2.issue())
        with patch.object(sign44ae2,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            start=STORE_LBA*512
            paths=[]
            for i in range(2):
                with (v.reboot(m) if i else rig.live(m)) as x:
                    if i:catalog(x,oracle)
                    else:install(x,oracle,pkg)
                    b=Session(x,launch(x,pkg,True) if i else launch(x,pkg),out)
                    x.key('f1');x.key('f2');x.key('esc')
                    print('Page',type_in(b,'atlas.test/start'))
                    paths.extend(site)
                    for t in range(140):
                        raw=x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                        if b'Howrah' in raw and b'200 OK' in raw:break
                        if not t%20:print('Waiting',b.web(),[r.split()[:2] for _,_,r in requests])
                        time.sleep(1)
                    else:raise TimeoutError('render')
                    assert [r.split()[1] for _,_,r in requests]==paths
                    print('Request',requests[-1][2])
                    assert requests[-1][2].count(b'If-None-Match: "Map-9"\r\n')==i
                    assert b'https://atlas.test/route/map' in b.fields(0x540,"64s")[0]
                    b.capture('revalidated' if i else 'arrival')
                    close(x)
                    oracle.raw[start:start+196608]=expected(1+2*i)+(expected(2) if i else bytes(98304))
                    disk=x.g.disk.read_bytes()
                    if disk!=oracle.raw:
                        diff=[k for k in range(196608) if disk[start+k]!=oracle.raw[start+k]]
                        if diff:print('Bank differences',diff[:20],disk[start+DISK-LOCAL:start+DISK-LOCAL+200])
                    catalog(x,oracle);m.raw=disk
                    print('PASS exact profile banks',hashlib.sha256(disk[start:start+196608]).hexdigest())
                o.check()
                assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS full page 302 and 308, final URL, reboot, conditional 304, restored Howrah and 200 OK, media and TPM')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
