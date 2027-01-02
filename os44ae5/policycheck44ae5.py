"""Offline safety and identity regressions using the signed interpreter."""
from jobcheck44ae5 import Queue,struct,FIRST,TASKS,FOCUS,PATH,HTML,END,HTTP,LONG,PENDING,COOKIES
from layout44ae5 import NAME
from selection44ae5 import APPROVED

def verify():
    q=Queue()
    t=q.t
    def put(n,v):t.put(n,struct.pack('<I',v))
    t.put(NAME,b'atlas.test\0')
    def test(code,want):
        src=code+'document.getElementById("out").textContent=x;'
        assert q.load(src)==0,code
        assert q.value()==want,(code,q.value(),want)
    xhr='const r=new XMLHttpRequest();'
    opened=xhr+'r.open("GET","https://www.atlas.test/test");'
    test(xhr+'let x=r.withCredentials;','false')
    test(opened+'r.withCredentials=true;let x=r.withCredentials;','true')
    test(opened+'r.withCredentials=true;r.withCredentials=false;let x=r.withCredentials;','false')
    for bad in ['r.send();r.withCredentials=true;','r.withCredentials=1;','r.withCredentials="yes";']:
        assert q.load(opened+bad)==-1,bad
    assert q.load('const r=new FileReader();r.withCredentials=true;')==-1
    print('PASS XHR credentials default, assignment, reset and four invalid states or values')
    def cookie(s,want):
        test('document.cookie="'+s+'";let x=document.cookie;',want)
    cookie('k=old; Max-Age=100; Secure; Path=/','k=old')
    flags=t.mem[COOKIES+36]
    assert flags&0x20 and not flags&0x80
    for attr in ['SameSite=None','SameSite=None; Secure; SameSite=Lax','SameSite=Strict; SameSite=None; Secure']:
        cookie('k=bad; Path=/; '+attr,'k=old')
    cookie('k=blue; Path=/; Max-Age=60; Secure; SameSite=None','k=blue')
    assert t.mem[COOKIES+36]&0xb8==0xb8
    cookie('k=; Path=/; SameSite=None; Secure; Max-Age=0','')
    print('PASS legacy Max-Age bit independent of SameSite, conflicting flags, Secure requirement and deletion')
    page=b'''<body><input type="file" id="ticket"><input type="file" id="other"><p id="out">?</p><script>
const first=document.getElementById("ticket");
const second=document.getElementById("other");
const a=first.files;
const b=second.files;
const start=a.length;
document.getElementById("ticket").addEventListener("change",()=>{
 document.getElementById("out").textContent=start*100+a.length*10+b.length;
});
document.getElementById("other").addEventListener("change",()=>{
 document.getElementById("out").textContent=start*100+a.length*10+b.length;
});
</script></body>'''
    t.put(FOCUS,bytes(0x5000))
    t.put(PATH,b'/form\0')
    put(END,len(page))
    t.put(HTML,struct.pack('<Q',t.base+HTTP))
    t.arena[0x200000+HTTP:0x200000+HTTP+len(page)+64]=page+bytes(64)
    assert t.run('unit')==0 and q.value()=='?'
    # Inject a completed record, independently of disk delivery, to exercise
    # retargeting with the same two retained JS references.
    for i,(name,count,expected) in enumerate([(b'ticket',2,'20'),(b'other',1,'1'),(b'ticket',4,'40')]):
        ref=LONG+4096+i*128
        put(FIRST,1)
        put(PENDING,1)
        put(TASKS+48,1)
        put(APPROVED,ref)
        put(ref,count)
        put(ref+32,len(name))
        t.put(ref+36,name)
        assert q.step(0)==1 and q.value()==expected,(name,q.value())
        assert q.step(1)==0 and q.word(ref+24)
    print('PASS two retained lists, three changes, previous list cleared and one dispatch per completion')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    verify()
