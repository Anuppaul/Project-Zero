"""Fetch keeps response metadata after an await, with CORS filtering."""
from status44ae6 import desk,exercise,reply,Path,sys

def run(out):
    foreign=b'Access-Control-Allow-Origin: https://atlas.test\r\nContent-Language: en-GB\r\nETag: Private\r\n'
    site={b'/created':reply(b'201 Created',b'New',b'ETag: River-A\r\n'),
          b'/zero':reply(b'200 OK'),b'/fail':reply(b'503 Busy',b'Later'),
          b'/foreign':reply(b'404 Gone',b'Absent',foreign),
          b'/no':reply(b'404 Missing',b'Should not arrive')}
    expected={b'Created':b'201 Created',b'Okay':b'true',b'Empty':b'0',b'Failed':b'false',
              b'Body':b'Later',b'Language':b'en-GB',b'Policy':b'Denied'}
    script=b"""
async function work(){
 const a=await fetch("/created");
 const b=await fetch("/fail");
 const text=await b.text();
 document.getElementById("Created").textContent=a.status+" "+a.statusText;
 document.getElementById("Okay").textContent=a.ok;
 document.getElementById("Failed").textContent=b.ok;
 document.getElementById("Body").textContent=text;
}
work();
fetch("/zero").then(r=>r.text()).then(s=>{document.getElementById("Empty").textContent=s.length;});
fetch("https://www.atlas.test/foreign",{mode:"cors"}).then(r=>{document.getElementById("Language").textContent=r.headers.get("Content-Language");});
fetch("https://www.atlas.test/no",{mode:"cors"}).catch(()=>{document.getElementById("Policy").textContent="Denied";});
"""
    site[b'/desk']=b'text/html',desk(b'Fetch outcomes',expected,script)
    def check(raw):
        assert sorted(x.split()[1] for x in raw)==sorted(site)
        assert sum(b'Origin: https://atlas.test\r\n' in x for x in raw)==2
        print('PASS retained Fetch status after await, ok range, zero length, 503 body, CORS field and denied foreign error')
    exercise(out,site,expected,'outcome',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
