"""Offline envelope and property probes. The separate guest tests exercise TLS."""
from jobcheck44ae3 import Queue,Test,entry,unpack,release,NAME,interpreter
from layout44ae3 import SP,FIRST,HEADLEN,USED,API_BODY,FORMAT,KIND,ACTIVE,d,struct
from xhr44ae3 import OBJECT_X

def verify():
    def emit(a):
        a.l('buffer')
        a.h('4889a5'+d(SP)+'488d9d'+d(FIRST)+'8b85'+d(HEADLEN)+'4c8d8405'+d(API_BODY))
        a.h('448b8d'+d(USED)+'4129c1 48c7c6f0ffffff')
        a.r('e8','js_entry')
        a.h('31c0 c3')
        entry(a)
    assert unpack(release()[1][NAME]).count(interpreter())==1
    q=Queue.__new__(Queue)
    t=q.t=Test(emit,['buffer','unit','step'])
    def put(n,v):t.put(n,struct.pack('<I',v))
    out='document.getElementById("out").textContent='
    def run(expression,want,code=429,xhr=False,foreign=False):
        src=out+expression+';'
        if xhr:
            src='const r=new XMLHttpRequest();r.open("GET","/api");r.onload=()=>{'+src+'};r.send();'
        else:src='fetch("/api").then(r=>{'+src+'});'
        assert q.load(src)==0,src
        head=b'HTTP/1.1 %d Case Kept\r\ncontent-type: text/plain\r\ncontent-length: 3\r\netag:  AbC-1 \t\r\nretry-after: 10\r\nset-cookie: hidden=yes\r\npragma: a\r\npragma: b\r\n\r\n'%code
        put(HEADLEN,len(head));put(USED,len(head)+3)
        t.put(API_BODY,head+b'abc')
        put(KIND,4);put(ACTIVE,FIRST);put(FORMAT,code)
        if foreign:
            if xhr:put(OBJECT_X+92,1)
            else:
                t.put(FIRST+387,b'\x04')
                put(FIRST+412,1)
        assert t.run('buffer')==0
        t.put(API_BODY,bytes(len(head)+3))
        put(FIRST,2 if xhr else 1)
        assert q.step(1000)==1,(expression,q.word(FIRST+36))
        assert q.value()==want,(expression,q.value(),want)
    # Reload the same receive window and slot. Keep both locals live.
    for expr,want in [('a.status', '201'), ('a.bodyUsed','false'), ('b.bodyUsed','true'),
                      ('b.ok','false'), ('b.headers.get("ETag")','Two'), ('a.headers.get("etag")','One'),
                      ('b.statusText','Busy'), ('text','abc'), ('b.status','503'), ('a.ok','true')]:
        src=('async function work(){const a=await fetch("/one");const b=await fetch("/two");'
             'const text=await b.text();'+out+expr+';}work();')
        assert q.load(src)==0
        for code,reason,etag in [(201,b'Created',b'One'),(503,b'Busy',b'Two')]:
            head=b'HTTP/1.1 %d %s\r\ncontent-length: 3\r\netag: %s\r\n\r\n'%(code,reason,etag)
            put(HEADLEN,len(head));put(USED,len(head)+3);t.put(API_BODY,head+b'abc')
            put(KIND,4);put(ACTIVE,FIRST);put(FORMAT,code)
            assert t.run('buffer')==0
            t.put(API_BODY,bytes(len(head)+3))
            put(FIRST,1)
            assert q.step(1000)==1
        assert q.value()==want,(expr,q.value(),want)
    print('PASS 10 retained properties and body values after two awaits and one text read')
    for code in (200,201,206,299,300,304,404,429,503,599):
        run('r.status',str(code),code)
        run('r.ok',str(200<=code<300).lower(),code)
        run('r.status',str(code),code,True)
    print('PASS 30 Fetch and XHR properties after erasing the receive window')
    for xhr in (False,True):
        run('r.statusText','Case Kept',xhr=xhr)
        for foreign in (False,True):
            get='r.getResponseHeader' if xhr else 'r.headers.get'
            for key,want in [('ETag','' if foreign else 'AbC-1'),('Retry-After','' if foreign else '10'),('CONTENT-length','3'),('Content-Type','text/plain'),('Set-Cookie',''),('Missing',''),('Pragma','')]:
                run(get+'("'+key+'")',want,xhr=xhr,foreign=foreign)
    run('r.status+" "+r.responseText','429 abc',xhr=True)
    run('r.status+" "+r.statusText','429 Case Kept')
    run('r.status+" length "+r.responseText.length','429 length 3',xhr=True)
    run('r.headers.get("etag").length','5')
    print('PASS numeric status concatenation and chained text/header lengths')
    print('PASS 28 field reads and two reason phrases including cross-origin limits, duplicates and hidden cookies')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    verify()
