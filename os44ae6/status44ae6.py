"""Concurrent XHR status and response fields on the actual desktop."""
from typed44ae6 import desk,exercise,Path,sys

def reply(status,data=b'',fields=b'',mime=b'text/plain',chunked=False):
    def respond(peer):
        wire=b'HTTP/1.1 '+status+b'\r\n'+fields
        if mime:wire+=b'Content-Type: '+mime+b'\r\n'
        if chunked:
            wire+=b'Transfer-Encoding: chunked\r\n'
            body=b'%X\r\n'%len(data)+data+b'\r\n0\r\n\r\n' if data else b'0\r\n\r\n'
        else:
            if not status.startswith((b'204 ',b'304 ')):wire+=b'Content-Length: %d\r\n'%len(data)
            body=data
        peer.sendall(wire+b'Connection: close\r\n\r\n'+body)
    return respond

def run(out):
    site={
        b'/create':reply(b'201 Created',b'One',b'ETag: AbC-93\r\n'),
        b'/empty':reply(b'204 No Content',mime=None),
        b'/gone':reply(b'404 Not Found',b'Missing',chunked=True),
        b'/busy':reply(b'429 Too Many Requests',b'Later',b'Retry-After: 12\r\n'),
        b'/json':reply(b'422 Unprocessable Content',b'{"count":37}',mime=b'application/json'),
        b'/bad':reply(b'6x1 Bad',b'Bad')}
    cases=[
        (b'Created',b'/create',b'r.status+" "+r.statusText',b'201 Created'),
        (b'Entity',b'/create',b'r.getResponseHeader("eTaG")',b'AbC-93'),
        (b'Empty',b'/empty',b'r.status+" length "+r.responseText.length',b'204 length 0'),
        (b'Chunked',b'/gone',b'r.status+" "+r.response',b'404 Missing'),
        (b'Retry',b'/busy',b'r.getResponseHeader("Retry-After")',b'12'),
        (b'JSON',b'/json',b'r.response.count',b'37'),
        (b'Invalid',b'/bad',b'r.status',b'0')]
    expected={}
    script=b''
    for i,(name,path,expr,result) in enumerate(cases):
        expected[name]=result
        var=b'x%d'%i
        script+=b'const '+var+b'=new XMLHttpRequest();'+var+b'.open("GET","'+path+b'");'
        if name==b'JSON':script+=var+b'.responseType="json";'
        event=b'onerror' if name==b'Invalid' else b'onload'
        script+=var+b'.'+event+b'=()=>{document.getElementById("'+name+b'").textContent='+expr.replace(b'r.',var+b'.')+b';};'+var+b'.send();'
    site[b'/desk']=b'text/html',desk(b'HTTP responses',expected,script)
    def check(raw):
        assert sorted(x.split()[1] for x in raw)==sorted([b'/desk']+[v[1] for v in cases])
        print('PASS seven concurrent XHR outcomes, reason phrase, mixed-case header, empty reply, chunked 404, retry, typed 422 and malformed status')
    exercise(out,site,expected,'status',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
