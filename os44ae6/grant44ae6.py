"""Two binary credentialed uploads. Only one preflight authorizes its body."""
from typed44ae6 import *

def run(out):
    origin=b'Access-Control-Allow-Origin: https://atlas.test\r\n'
    consent=b'Access-Control-Allow-Credentials: true\r\n'
    permission=b'Access-Control-Allow-Methods: POST\r\nAccess-Control-Allow-Headers: content-type\r\n'
    seen=set()
    def endpoint(path):
        def respond(peer):
            headers=origin+consent
            if path!=b'/seed' and path not in seen:
                seen.add(path)
                if path==b'/deny':headers=origin
                peer.sendall(b'HTTP/1.1 204 No Content\r\n'+headers+permission+b'Connection: close\r\n\r\n')
                return
            if path==b'/seed':
                headers+=b'Set-Cookie: theme=red; Secure; SameSite=None; Path=/\r\n'
            peer.sendall(b'HTTP/1.1 200 OK\r\n'+headers+b'Content-Type: text/plain\r\nContent-Length: 4\r\nConnection: close\r\n\r\nDone')
        return respond
    script=b"""
const payload=new Blob([new Uint8Array([0,255,13,10])],{type:"application/octet-stream"});
const a=new XMLHttpRequest();
a.open("POST","https://www.atlas.test/put");
a.withCredentials=true;
a.onload=()=>{document.getElementById("Upload").textContent=a.response;};
const b=new XMLHttpRequest();
b.open("POST","https://www.atlas.test/deny");
b.withCredentials=true;
b.onerror=()=>{document.getElementById("Blocked").textContent="Denied";};
const c=new XMLHttpRequest();
c.open("GET","https://www.atlas.test/seed");
c.withCredentials=true;
c.onload=()=>{a.send(payload);b.send(payload);};
c.send();
"""
    expected={b'Upload':b'Done',b'Blocked':b'Denied'}
    site={path:endpoint(path) for path in (b'/put',b'/deny',b'/seed')}
    site[b'/desk']=b'text/html',desk(b'Upload permission',expected,script)
    def check(raw):
        trace=[tuple(x.split()[:2]) for x in raw[1:]]
        print('Wire',trace)
        expected=[(b'GET',b'/seed'),(b'OPTIONS',b'/put'),(b'OPTIONS',b'/deny'),(b'POST',b'/put')]
        assert sorted(trace)==sorted(expected) and trace[0]==expected[0]
        assert trace.index(expected[1])<trace.index(expected[-1])
        for r in raw[1:]:
            head,body=r.split(b'\r\n\r\n',1)
            assert b'Host: www.atlas.test\r\n' in r and b'Origin: https://atlas.test\r\n' in r
            if r.startswith(b'POST '):
                assert b'Cookie: theme=red\r\n' in r and body==bytes([0,255,13,10])
            else:
                assert b'cookie:' not in head.lower() and not body
            if r.startswith(b'OPTIONS '):
                assert b'Access-Control-Request-Method: POST\r\n' in r and b'Access-Control-Request-Headers: content-type\r\n' in r
        print('PASS two cookie-free preflights, one credentialed POST, no body after missing opt-in')
    exercise(out,site,expected,'grant',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
