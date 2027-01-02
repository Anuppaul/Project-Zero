"""XHR reads a fresh response twice, writes, then reads the new version."""
from status44ae4 import reply,exercise,desk,Path,sys

def run(out):
    replies=iter([reply(b'200 OK',b'West',b'Cache-Control: max-age=600\r\n'),
                  reply(b'200 OK',b'Updated'),
                  reply(b'200 OK',b'East',b'Cache-Control: max-age=600\r\n')])
    def board(peer):next(replies)(peer)
    expected={b'Original':b'West',b'Cached':b'200 West',b'Post':b'Updated',b'Latest':b'East'}
    script=b"""
const a=new XMLHttpRequest();a.open("GET","/board");
const b=new XMLHttpRequest();b.open("GET","/board");
const c=new XMLHttpRequest();c.open("POST","/board");
const d=new XMLHttpRequest();d.open("GET","/board");
a.onload=()=>{document.getElementById("Original").textContent=a.responseText;b.send();};
b.onload=()=>{document.getElementById("Cached").textContent=b.status+" "+b.responseText;c.send("East");};
c.onload=()=>{document.getElementById("Post").textContent=c.responseText;d.send();};
d.onload=()=>{document.getElementById("Latest").textContent=d.responseText;};
a.send();
"""
    site={b'/desk':(b'text/html',desk(b'Updated destination',expected,script)),b'/board':board}
    def check(raw):
        assert [r.split()[:2] for r in raw]==[[b'GET',b'/desk'],[b'GET',b'/board'],[b'POST',b'/board'],[b'GET',b'/board']]
        assert raw[2].split(b'\r\n\r\n')[1]==b'East' and all(b'If-' not in r for r in raw)
        print('PASS XHR fresh hit, exact POST and unconditional replacement GET')
    exercise(out,site,expected,'change',check)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
