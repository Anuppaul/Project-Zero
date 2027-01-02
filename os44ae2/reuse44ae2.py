"""Exercise the guest's document cache against counted TLS requests."""
from status44ae2 import reply,exercise,desk,Path,sys
def run(out):
    stamp=b'Tue, 02 Jan 2024 08:00:00 GMT'
    count={}
    def pair(path,one,two):
        def answer(peer):
            count[path]=count.get(path,0)+1
            (one if count[path]==1 else two)(peer)
        return answer
    old=b'Cache-Control: no-cache\r\nETag: "Dock-A"\r\nLast-Modified: '+stamp+b'\r\n'
    site={b'/clock':reply(b'200 OK',b'Fresh',b'Cache-Control: max-age=600\r\n'),
          b'/dock':pair(b'/dock',reply(b'200 OK',b'Jetty',old),reply(b'304 Not Modified',fields=b'ETag: "Dock-A"\r\nCache-Control: max-age=60\r\n',mime=None)),
          b'/market':pair(b'/market',reply(b'200 OK',b'Old',b'Cache-Control: no-store\r\nETag: "P"\r\n'),reply(b'200 OK',b'New'))}
    expected={b'Cached':b'Fresh',b'Reused':b'Jetty',b'Status':b'200',b'Market':b'New'}
    script=b"""
async function clock(){
 const first=await fetch("/clock");const second=await fetch("/clock");
 const answer=await second.text();document.getElementById("Cached").textContent=answer;
}
async function docks(){
 const a=await fetch("/dock");const b=await fetch("/dock");const c=await fetch("/dock");
 const name=await c.text();document.getElementById("Reused").textContent=name;
 document.getElementById("Status").textContent=b.status;
}
async function market(){
 const before=await fetch("/market");const after=await fetch("/market");
 const value=await after.text();document.getElementById("Market").textContent=value;
}
clock();docks();market();
"""
    site[b'/desk']=b'text/html',desk(b'Conditional requests',expected,script)
    def check(raw):
        assert len(raw)==6
        def requests(path):return [r for r in raw if r.split()[1]==path]
        assert len(requests(b'/clock'))==1 and len(requests(b'/market'))==2
        one,two=requests(b'/dock')
        assert all(b'If-' not in r for r in raw if r!=two)
        assert two.count(b'If-None-Match: "Dock-A"\r\n')==1
        assert two.count(b'If-Modified-Since: '+stamp+b'\r\n')==1
        print('PASS one fresh hit, two validators, 304 body and status reuse, refreshed hit and no-store refetch')
        print('Conditional request',two)
    from journey44ae2 import expected as bank
    final=[b'OK',b'text/plain',b'5',b'max-age=60',None,None,stamp,None,b'"Dock-A"',None,b'Jetty']
    exercise(out,site,expected,'reuse',check,bank(3,b'/dock',final)+bank(2))
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
