"""Disposable HTTP origin on the configured host, QMP input and framebuffer observations."""
from session44e import *
from native44e import *
from verify44d import mapping
from http.server import BaseHTTPRequestHandler,HTTPServer
from urllib.parse import urlsplit,parse_qs
import secrets,threading
from contextlib import contextmanager
from pathlib import Path
import sys
@contextmanager
def origin(m):
    requests=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def do_GET(self):
            query=parse_qs(urlsplit(self.path).query).get('q',[''])[0]
            nonce=secrets.token_hex(4)
            requests.append((self.path,self.headers.get('Host'),nonce))
            print('GET',*requests[-1],flush=True)
            title='Search results' if query else 'The observatory'
            cards=[('Night sky','Field notes','01'),('Blue sky','Photo essay','02'),('Sky atlas','Star maps','03')]
            found=[item for item in cards if query.lower() in item[0].lower()]
            body=('''<style>body{padding:18px;background:#edf3fa;color:#183552}
            h1{color:#104571;margin-top:14px;margin-bottom:6px}
            header{display:flex;justify-content:space-between;color:#006657;font-weight:bold}
            small{width:138px}p{color:#42617b;margin-bottom:16px}
            div{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
            article{background:white;padding:15px;border-radius:9px;min-height:125px}
            h2{color:#047c72;font-size:14px;margin-bottom:16px}
            h3{margin-bottom:5px}footer{margin-top:18px;color:#42617b;font-size:13px}</style>
            <body><header><small>ORBIT / SEARCH</small><small>SPACE  +  SCIENCE</small></header>
            <h1>'''+title+'</h1><p>'+str(len(found))+' matches for '+query+'</p><div>'+''.join(
                '<article><h2>'+num+'</h2><h3><a href="/story/'+num+'">'+k+'</a></h3>'+v+'</article>' for k,v,num in found)+
                '</div><footer>Peer library / Response '+nonce+'</footer></body>').encode()
            if not query:
                body=body.replace(b'3 matches for ',b'Selected collection')
            if self.path=='/large':body+=b' '*8000
            if self.path=='/short':body=b'<p>Truncated</p>'
            if self.path.startswith('/story/'):
                body=('<style>body{background:#f3f7fa;padding:28px}h1{color:#0b6577;margin-bottom:15px}</style>'
                      '<body><h1>Night sky</h1><p>The Moon reflects light from the Sun.</p><p>'+nonce+'</p></body>').encode()
            if self.path=='/missing':self.send_response(404)
            else:self.send_response(200)
            self.send_header('Content-Type','text/html; charset=utf-8')
            self.send_header('Content-Length',str(len(body)+(self.path=='/short')))
            if self.path=='/twice':self.send_header('Content-Length',str(len(body)))
            self.send_header('Connection','close')
            self.end_headers()
            self.wfile.write(body)
    with HTTPServer(('127.0.0.1',m.srv.peer.addr[1]),Handler) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        try:yield requests
        finally:server.shutdown();thread.join()
def type_in(b,s):
    b.key('l')
    for ch in s:b.key({' ':'spc','/':'slash','.':'dot',':':'semicolon'}.get(ch,ch))
    assert b.fields(0x230,'40s')[0].split(b'\0')[0]==s.encode()
    return b.key('ret')
def run(out):
    out.mkdir()
    with machine({}) as (m,pkg,medium,o),origin(m) as requests:
        oracle=lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            b=Session(x,launch(x,pkg),out)
            b.capture('start')
            mapping(b)
            def response(path):
                req,host,token=requests[-1]
                assert (req,host)==(path,'peer.test')
                assert b.web()[3]==10 and b.web()[15]>0,b.web()
                commands=x.g.memory(x.p+FROZEN,b.web()[15]*128)
                assert token.encode() in commands
                assert b.fields(0x540,'64s')[0].split(b'\x00')[0]==('http://peer.test'+path).encode()
                print('PASS matching origin, target, address bar and fresh server text',path,token)
                return token
            assert type_in(b,'sky')[3]==7 and not requests
            print('PASS denied before grant')
            x.key('f1');x.key('f2');print('GRANT',rig.ui(x));x.key('esc')
            type_in(b,'sky')
            b.capture('search')
            token=response('/search?q=sky')
            b.key('r')
            assert response('/search?q=sky')!=token
            b.key('f')
            b.capture('narrow')
            assert len(requests)==2 and b.web()[3]==10
            b.key('f')
            # Hit the actual box of the first returned link.
            cmds=x.g.memory(x.p+FROZEN,b.web()[15]*128)
            off=next(i for i in range(0,len(cmds),128) if cmds[i+40:i+49]==b'Night sky')
            left,top=struct.unpack_from('<II',cmds,off+4)
            b.click(left+9,top+72)
            response('/story/01')
            b.capture('story')
            b.key('left')
            response('/search?q=sky')
            b.key('left')
            assert b.web()[3]==0
            type_in(b,'blue sky')
            response('/search?q=blue%20sky')
            b.capture('phrase')
            type_in(b,'http://peer.test/atlas')
            response('/atlas')
            b.capture('atlas')
            for term in ['peer.test/missing','peer.test/short','peer.test/twice','peer.test/large']:
                assert type_in(b,term)[3]==7
            before=len(requests)
            for term in ('other.test','https://peer.test'):
                assert type_in(b,term)[3]==7 and len(requests)==before
            x.key('f1');x.key('f2');x.key('esc')
            assert type_in(b,'sky')[3]==7 and len(requests)==before
            print('PASS reload, reflow without request, Back, 404, short body, duplicate length, over budget, unknown origin, no HTTPS downgrade, revoke')
            close(x);catalog(x,oracle)
            m.raw=x.g.disk.read_bytes()
        o.check()
        assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
        print('PASS network session left PZFS, catalog, media and TPM intact')
if __name__=='__main__':run(Path(sys.argv[1]))
