"""Verify credential policy on a disposable two-name TLS peer."""
from typed44ae5 import *

def run(out):
    origin=b'Access-Control-Allow-Origin: https://atlas.test\r\n'
    grant=b'Access-Control-Allow-Credentials: true\r\n'
    both=origin+grant
    def reply(headers):
        def respond(peer):
            peer.sendall(b'HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n'+headers+b'Content-Length: 2\r\nConnection: close\r\n\r\nOK')
        return respond
    cases=[(b'Exact',both,b'OK'),(b'Anonymous',origin,b'OK'),
           (b'Missing',origin,b'Denied'),(b'Wildcard',origin.replace(b'https://atlas.test',b'*')+grant,b'Denied'),
           (b'Duplicate',both+grant,b'Denied'),(b'Case',both.replace(b'true',b'True'),b'Denied')]
    site={b'/seed':reply(both+b'Set-Cookie: theme=blue; Path=/; Secure; HttpOnly; SameSite=None\r\n'
                           b'Set-Cookie: other=red; Path=/; Secure; SameSite=Lax\r\n'
                           b'Set-Cookie: plain=yellow; Path=/; SameSite=None\r\n'),b'/fetch':reply(both)}
    script=b'document.cookie="local=ok; Secure; Path=/";'
    calls=b''
    expected={b'Fetch':b'OK'}
    for i,(name,headers,result) in enumerate(cases):
        site[b'/'+name]=reply(headers)
        expected[name]=result
        var=b'r%d'%i
        js=b'const req=new XMLHttpRequest();req.open("GET","https://www.atlas.test/'+name+b'");'
        js+=b'req.withCredentials='+ (b'false' if i==1 else b'true')+b';'
        js+=b'req.onload=()=>{document.getElementById("'+name+b'").textContent=req.response;};'
        js+=b'req.onerror=()=>{document.getElementById("'+name+b'").textContent="Denied";};'
        script+=js.replace(b'req',var)
        calls+=var+b'.send();'
    script+=b'const seed=new XMLHttpRequest();seed.open("GET","https://www.atlas.test/seed");seed.withCredentials=true;'
    script+=b'seed.onload=()=>{'+calls+b'fetch("https://www.atlas.test/fetch",{mode:"cors",credentials:"include"}).then(r=>r.text()).then(t=>{document.getElementById("Fetch").textContent=t;});};seed.send();'
    site[b'/desk']=b'text/html',desk(b'Cross-origin privacy',expected,script)
    def check(raw):
        assert sorted(x.split()[1] for x in raw)==sorted(site)
        assert raw[1].startswith(b'GET /seed ')
        for req in raw[1:]:
            path=req.split()[1]
            assert b'Host: www.atlas.test\r\n' in req and b'Origin: https://atlas.test\r\n' in req
            cookies=[s for s in req.split(b'\r\n') if s.lower().startswith(b'cookie:')]
            print('Cookie fields',path,len(cookies))
            assert cookies==([] if path in (b'/seed',b'/Anonymous') else [b'Cookie: theme=blue'])
        print('PASS credentialed XHR and Fetch, anonymous omission, Secure SameSite=None filtering and four CORS denials')
    exercise(out,site,expected,'credentials',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
