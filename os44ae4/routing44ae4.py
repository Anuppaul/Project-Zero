"""Redirect methods, chained destinations and refusals on the guest."""
from status44ae4 import reply,exercise,desk,Path,sys

def run(out):
    def move(code,path):
        return reply(code+b' Move',b'<p>Moving</p>',b'Location: '+path+b'\r\n',b'text/html')
    site={b'/river/start':move(b'301',b'next'),b'/river/next':move(b'302',b'https://atlas.test/view'),
          b'/view':reply(b'200 OK',b'Arrival'),b'/submit':move(b'303',b'/receipt'),
          b'/receipt':reply(b'200 OK',b'Received'),b'/post':move(b'307',b'/again'),
          b'/again':move(b'308',b'/save'),b'/save':reply(b'201 Created',b'Saved'),
          b'/elsewhere':move(b'302',b'https://www.atlas.test/forbidden'),
          b'/invalid':move(b'302',b'//other.test/path')}
    expected={b'Route':b'Arrival',b'Receipt':b'Received',b'Saved':b'201 Saved',b'Foreign':b'Denied',b'Authority':b'Denied'}
    script=b"""
fetch("/river/start").then(r=>r.text()).then(s=>{document.getElementById("Route").textContent=s;});
fetch("/submit",{method:"POST",body:"Once"}).then(r=>r.text()).then(s=>{document.getElementById("Receipt").textContent=s;});
const req=new XMLHttpRequest();req.open("POST","/post");
req.onload=()=>{document.getElementById("Saved").textContent=req.status+" "+req.responseText;};
req.send("Record");
fetch("/elsewhere").catch(()=>{document.getElementById("Foreign").textContent="Denied";});
fetch("/invalid").catch(()=>{document.getElementById("Authority").textContent="Denied";});
"""
    site[b'/desk']=b'text/html',desk(b'Route changes',expected,script)
    def check(raw):
        assert sorted(r.split()[1] for r in raw)==sorted(site)
        for r in raw:
            method,path=r.split()[:2]
            body=r.split(b'\r\n\r\n')[1]
            assert b'Host: atlas.test\r\n' in r
            if path in (b'/post',b'/again',b'/save'):assert method==b'POST' and body==b'Record'
            elif path==b'/submit':assert method==b'POST' and body==b'Once'
            else:assert method==b'GET' and not body
        print('PASS all five redirect codes, same-host path resolution, 303 GET, 307 and 308 replay, two authority refusals')
    exercise(out,site,expected,'routing',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
