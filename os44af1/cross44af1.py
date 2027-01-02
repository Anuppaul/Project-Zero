"""Two TLS authorities on the same private peer. Check wire headers and results."""
from typed44af1 import *
def run(out):
    def reply(allow,data):
        def send(peer):
            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n'+allow+b'Set-Cookie: foreign=wrong; Path=/; Secure\r\nContent-Length: %d\r\nConnection: close\r\n\r\n'%len(data)+data)
        return send
    yes=b'Access-Control-Allow-Origin: https://atlas.test\r\n'
    star=b'access-control-allow-origin: *\r\n'
    cases=[(b'Exact',yes,b'Allowed'),(b'Wildcard',star,b'Public'),(b'Missing',b'',b'Denied'),(b'Wrong',yes.replace(b'atlas',b'other'),b'Denied'),(b'Duplicate',yes+star,b'Denied')]
    expected={}
    site={}
    script=b'document.cookie="local=ok; Path=/; Secure";'
    for i,(key,headers,result) in enumerate(cases):
        expected[key]=result
        site[b'/'+key]=reply(headers,result if result!=b'Denied' else b'Not allowed')
        code=b'const req=new XMLHttpRequest();req.open("GET","https://www.atlas.test/'+key+b'");req.onload=()=>{document.getElementById("'+key+b'").textContent=req.response;};req.onerror=()=>{document.getElementById("'+key+b'").textContent="Denied";};req.send();'
        script+=code.replace(b'req',b'r%d'%i)
    script+=b'const last=new XMLHttpRequest();last.open("GET","/home");last.onload=()=>{document.getElementById("Home").textContent=last.response;};last.send();'
    expected[b'Home']=b'Original'
    site[b'/home']=b'text/plain',b'Original'
    site[b'/desk']=b'text/html',desk(b'Origin policy',expected,script)
    def check(requests):
        assert sorted(r.split()[1] for r in requests)==sorted(site)
        for r in requests[1:]:
            if r.startswith(b'GET /home '):
                assert b'Host: atlas.test\r\n' in r and b'Cookie: local=ok\r\n' in r
            else:
                assert b'Host: www.atlas.test\r\n' in r and b'Origin: https://atlas.test\r\n' in r
                assert b'cookie:' not in r.lower()
        print('PASS exact and wildcard CORS, missing, wrong and duplicate denials, original host and cookie isolation')
    exercise(out,site,expected,'origins',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
