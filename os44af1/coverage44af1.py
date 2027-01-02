"""External capability probes. Generated snippets only, no third-party code."""
from script44af1 import Test,emit,FOCUS,PATH,END,HTML,HTTP,release,NAME,interpreter,struct
from extent44af1 import unpack
def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    examples=[
        ('boolean predicate','const a=[1,7];const full=a.some(n=>n===7);let out=0;if(full){out=6;}'),
        ('callback scope','const a=[1,2,3];const out=a.map(x=>a.filter(y=>x!==y).length).reduce((s,n)=>s+n,0);'),
        ('for of','const a=[1,2,3];let out=0;for(const n of a){out+=n;}'),
        ('counted for','let out=0;for(let i=0;i<4;i++){out+=i;}'),
        ('window property','window.score=6;const out=window.score;'),
        ('function expression','const plus=function(a){return a+1;};const out=plus(5);'),
        ('immediate function','const out=(function(){return 6;})();'),
        ('prototype and new','function Item(){}Item.prototype.count=6;const item=new Item();const out=item.count;'),
        ('try catch','let out=0;try{throw 6;}catch(n){out=n;}'),
        ('block arrow','const a=[3];const result=a.map(x=>{return x*2;});const out=result[0];'),
        ('string coercion','const out=Number("6");'),
        ('optional chaining','const data={score:6};const out=data?.score;')]
    count=0
    for label,script in examples:
        raw=b'<p id="probe">pending</p><script>'+script.encode()+b'document.getElementById("probe").textContent=out;</script>'
        t.put(FOCUS,bytes(0x5000));t.put(PATH,b'/checks\0')
        t.put(END,struct.pack('<I',len(raw)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
        start=0x200000+HTTP
        t.arena[start:start+len(raw)+64]=raw+bytes(64)
        status=t.run('unit')
        n=struct.unpack_from('<I',t.mem,END)[0]
        ok=status==0 and b'<p id="probe">6</p>' in t.arena[0x100000:0x100000+n]
        print('PASS' if ok else 'GAP',label)
        count+=int(ok)
    print('Selected syntax probes',count,'of',len(examples),'including nine gaps recorded in v31')
    assert count==len(examples)
if __name__=='__main__':run()
