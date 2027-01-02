"""CORS preflight and explicit cross-host Fetch, including a denied POST."""
from typed44af1 import *
def run(out):
    allow=b'Access-Control-Allow-Origin: https://atlas.test\r\n'
    reply=b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n'+allow+b'Content-Length: 4\r\nConnection: close\r\n\r\nDone'
    def route(path):
        def receive(peer):
            count[path]+=1
            if path!=b'/read' and count[path]==1:
                hdr=allow+b'Access-Control-Allow-Methods: POST\r\n'
                if path==b'/send':hdr+=b'Access-Control-Allow-Headers: content-type\r\n'
                peer.sendall(b'HTTP/1.1 204 No Content\r\n'+hdr+b'Connection: close\r\n\r\n')
            else:peer.sendall(reply)
        return receive
    script=b'''
const f=new Blob([new Uint8Array([0,255,10,13])],{type:"application/octet-stream"});
const a=new XMLHttpRequest();
a.open("POST","https://www.atlas.test/send");
a.upload.onprogress=(e)=>{document.getElementById("Bytes").textContent=e.loaded;};
a.onload=()=>{document.getElementById("Upload").textContent=a.responseText;};
a.onerror=()=>{document.getElementById("Upload").textContent="Failed";};
a.send(f);
const b=new XMLHttpRequest();
b.open("POST","https://www.atlas.test/deny");
b.onerror=()=>{document.getElementById("Blocked").textContent="Refused";};
b.send(f);
fetch("https://www.atlas.test/read",{mode:"cors"}).then(r=>r.text()).then(t=>{document.getElementById("Fetch").textContent=t;});
'''
    expected={b'Upload':b'Done',b'Bytes':b'4',b'Blocked':b'Refused',b'Fetch':b'Done'}
    site={b'/desk':(b'text/html',desk(b'Preflight checks',expected,script))}
    count={path:0 for path in (b'/read',b'/send',b'/deny')}
    site.update({path:route(path) for path in count})
    def check(raw):
        trace=[tuple(x.split()[:2]) for x in raw[1:]]
        print('Wire',trace)
        assert sorted(trace)==sorted([(b'OPTIONS',b'/send'),(b'OPTIONS',b'/deny'),(b'POST',b'/send'),(b'GET',b'/read')])
        assert trace.index((b'OPTIONS',b'/send'))<trace.index((b'POST',b'/send'))
        for r in raw[1:]:
            head,body=r.split(b'\r\n\r\n',1)
            assert b'Host: www.atlas.test\r\n' in r and b'Origin: https://atlas.test\r\n' in r
            if r.startswith(b'OPTIONS '):
                assert not body and b'Access-Control-Request-Method: POST\r\n' in r and b'Access-Control-Request-Headers: content-type\r\n' in r
            if r.startswith(b'POST '):assert body==bytes([0,255,10,13])
        print('PASS two OPTIONS requests, 204 permission, four binary bytes, denied POST absent and Fetch CORS')
    exercise(out,site,expected,'preflight',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
