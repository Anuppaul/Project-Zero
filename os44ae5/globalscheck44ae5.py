"""External readback of fresh document state with transport disabled."""
from script44ae5 import Test,emit,FOCUS,PATH,END,HTML,HTTP,release,NAME,interpreter,struct
from extent44ae5 import unpack
from layout44ae5 import NAME as HOST,LAST,RUNS

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    def check(host,path,setup,expr,expected):
        url='https://'+host+path
        raw=('<p id="out">pending</p><script>'+setup+
             'window.document.getElementById("out").textContent='+expr+';</script>').encode()
        t.put(FOCUS,bytes(0x5000))
        for slot,value in [(HOST,host),(PATH,path),(LAST,url)]:
            t.put(slot,value.encode()+bytes(1))
        t.put(END,struct.pack('<I',len(raw)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP))
        base=0x200000+HTTP
        t.arena[base:base+len(raw)+64]=raw+bytes(64)
        status=t.run('unit')
        n=struct.unpack_from('<I',t.mem,END)[0]
        text=t.arena[0x100000:0x100000+n].split(b'<p id="out">')[1].split(b'</p>')[0]
        assert status==0 and text==expected.encode(),(expr,expected,status,text)
    for i in range(8):
        host=f'harbour{i}.test'
        path=f'/docks/{i}'
        query=f'?stop=Pier+{i}&mode=%42oat'
        for expr,expected in [
            ('window.location.hostname',host),('location.href','https://'+host+path+query),
            ('location.pathname',path),('self.location.search',query),('location.protocol','https:'),
            ('window.navigator.platform','Zero OS x86_64'),
            ('navigator.userAgent','ZeroBrowser/35.0 (Project Zero interoperability test)')]:
            check(host,path+query,'',expr,expected)
        setup='const q=new URLSearchParams(window.location.search);'
        for expr,expected in [('q.get("stop")',f'Pier {i}'),('q.has("mode")','true'),
                              ('q.get("mode")','Boat'),('q.get("unknown")??"empty"','empty')]:
            check(host,path+query,setup,expr,expected)
        check(host,path,'','location.search','')
    print('PASS 96 location, navigator, query and window.document reads on eight synthetic origins')
    churn=('function recycle(n){let q=[{i:n}];q.push(q);}'
           'let i=0;while(i<320){recycle(i);i++;}')
    for setup,expr,expected in [
        ('function Item(n){this.n=n;}Item.prototype.cost=21;window.ticket=new Item(8);',
         'window.ticket.n+window.ticket.cost','29'),
        ('let parent={v:42};const child=Object.create(parent);parent.v=8;', 'child.v','8'),
        ('window.score="Harbour";','window.score','Harbour'),
        ('const q=new URLSearchParams("?a=boat");','q.get("a")','boat')]:
        check('atlas.test','/',setup+churn,expr,expected)
        runs,freed=struct.unpack_from('<II',t.mem,RUNS)
        assert runs>=19 and freed>=600
        print('PASS',expr,'after',runs,'collections and',freed,'reclaimed cells')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
