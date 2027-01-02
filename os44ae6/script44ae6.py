"""Exercise the signed interpreter on x86-64 with all network edges disabled."""
from application44ae6 import *
from resources44h import DEFAULT
from js44ae6 import javascript,interpreter
from probe44ae6 import Test
from sign44ae6 import release,NAME
import random

def emit(a):
    a.l('unit');a.h('4889a5'+d(SP));a.r('e8','compose');a.h('31c0c3')
    a.l('transfer');a.l('target_end');a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    resources(a)

def suite():
    raw=interpreter()
    from extent44ae6 import unpack
    assert unpack(release()[1][NAME]).count(raw)==1
    print('PASS identical signed interpreter',len(raw))
    t=Test(emit,['unit'])
    def test(body):
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/section/doc\0')
        t.put(END,struct.pack('<I',len(body)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
        off=0x200000+HTTP
        t.arena[off:off+len(body)+64]=body+bytes(64)
        result=t.run('unit')
        if result==-1:return None
        assert result==0
        n=struct.unpack_from('<I',t.mem,END)[0]
        html=t.arena[0x100000:0x100000+n]
        assert html.startswith(DEFAULT)
        return html[len(DEFAULT):]
    prefix=b'<body><p id="num">'
    suffix=b'</p><p>Unchanged</p></body>'
    def script(js,old=b'waiting'):
        return test(prefix+old+suffix[:-7]+b'<script>'+js+b'</script></body>')
    setter=b'document.getElementById("num").textContent='
    target=b'document.getElementById("num")'
    assert script(target+b'.append(" end");'+target+b'.prepend("start ");')==prefix+b'start waiting end'+suffix
    assert script(target+b'.replaceChildren("Yes");'+target+b'.textContent+="!";')==prefix+b'Yes!'+suffix
    assert script(target+b'.remove();')==b'<body><p>Unchanged</p></body>'
    for attrs in (b'class="old" id="num"', b'id="num" class="old"'):
        case=b'<p '+attrs+b'>unchanged</p>'
        assert test(case+b'<script>'+target+b'.className="blue-theme";</script>')==case.replace(b'old',b'blue-theme')
        assert test(case+b'<script>'+target+b'.className="a b";</script>') is None
    assert script(target+b'.append("<b>");') is None
    print('PASS append, prepend, replaceChildren, textContent +=, remove, className and rejected unsafe text')
    def result(code,want):
        out=script(code+b';'+setter+want[0]+b';')
        assert out==prefix+str(want[1]).encode()+suffix,(code,out,want)
    result(b'let q={cost: 2, seats: 3}; q.cost += 4; q.seats++',(b'q.cost*q.seats',24))
    result(b'const a=[4,8,12]; let x=1; a[x]+=2; a.push(7); let b=a.pop()',(b'b+a[x]+a.length',20))
    result(b'let a=[];a.push(12);a.push(a[0]+5);a[0]++',(b'a[0]+a[1]',30))
    for n in range(40):
        result(b'let a=[2,4,7];let p={price:%d,extra:3};p.price*=a[%d]'%(n,n%3),(b'p.price+p.extra',n*[2,4,7][n%3]+3))
    for src in (b'let q={a:1,a:2};',b'let q={a:1};q.b+=2;',b'let a=[2];a[1]++;',b'let a=[];a.pop();',
                b'let a=[0];a.length=3;',b'let a=[1];a[-1]+=2;',b'let a=['+b'1,'*61+b'];',
                b'let a={'+b''.join(b'x%d:1,'%i for i in range(11))+b'};',
                b''.join(b'let a%d=[];'%i for i in range(33))):
        assert script(src) is None,src
    print('PASS 43 object and array evaluations, updates, indexing, push, pop, length and 9 refusal cases')
    for i in range(24):
        result(b'let x=100;function area(x,y,z){x+=1;return x*y+z;}let k=area(%d,2,3)'%i,(b'k+x',(i+1)*2+103))
    result(b'function sq(a){return a*a;}function add(x,y){return x+y;}',(b'add(sq(2),sq(add(1,2)))',13))
    result(b'function prod(n){if(n<2){return 1;}return n*prod(n-1);}',(b'prod(5)',120))
    result(b'let t={days:2};let a=[10,20];function update(n){t.days+=n;}update(a[1])',(b't.days',22))
    for item in [b'function bad(x,x){}',b'function bad(x,y,z,w){}',b'return 2;',b'function f(x){}f();',
                 b'function f(x){}f(1,2);',b'function f(x){}let j=f(4);',b'function f(x){return f(x);}f(1);']:
        assert script(item) is None,item
    print('PASS 27 calls with arguments, parameter shadowing, recursion, return, mutations and 7 rejections')
    result(b'const a={x:8};let b=[2];function inc(p,q){p.x+=q[0];q.push(p.x);return q.length;}let k=inc(a,b)',(b'a.x+b[1]+k',22))
    code=b"let trip={title:'Delta',days:2};let r=[35];function price(m,f){return m.days*f[0];}"
    assert script(code+setter+b"trip.title+' costs '+price(trip,r)+' in '+trip.title;")==prefix+b'Delta costs 70 in Delta'+suffix
    assert script(code+b"function show(t){"+setter+b"t.title;}show(trip);")==prefix+b'Delta'+suffix
    for src in [b'let a=[a.push(1)];',b'let a={x:a.x};',code+b'trip.title++;',code+b'let n=trip.title*2;',b'let a={s:"<"};',
                b'function f(){'+target+b'.remove();return 1;}'+setter+b'f();']:
        assert script(src) is None,src[:80]
    print('PASS object and array arguments, shared mutations, string fields and 6 invalid operations')
    # Combined reference, alias, return and indexed mutation checks.
    for i in range(100):
        x,y=i%7, i*17-54
        code=(b'let a=[1,3,5,7,9,11,13];let m={n:0};'
              b'function edit(arr,model,k){arr[k]+=%d;model.n+=arr[k];return model.n;}'
              b'let total=edit(a,m,%d)'%(y,x))
        result(code,(b'total+m.n+a[%d]'%x,3*(x*2+1+y)))
    full=b'let a=['+b'2,'*60+b'];'
    result(full+b'let n=a.pop();a.push(42)',(b'a.length+a[59]+n',104))
    assert script(full+b'a.push(1);') is None
    result(b'let m={'+b''.join(b'p%d:%d,'% (k,k) for k in range(10))+b'}',(b'm.p9',9))
    assert script(b'let m={title:"'+b'a'*4092+b'"};'+setter+b'm.title;') is None
    assert script(b'let m={title:"'+b'a'*4092+b'"};') is not None
    assert script(b'let m={title:"'+b'a'*4092+b'"};let t={x:""};') is not None
    assert script(b'let a={s:"'+b'x'*4093+b'"};') is not None
    print('PASS 100 combined argument and mutation checks plus array, object and string pool boundaries')
    result(b'let q={};q.b=2;q.b*=4;function init(o){o.c=o.b+1;}init(q)',(b'q.b+q.c',17))
    result(b'let value=99;function calc(x){let value=x+1;const tax=3;value*=tax;return value;}',(b'calc(2)+calc(3)+value',120))
    result(b'function recurse(x){let k=x;if(x<1){return 0;}return recurse(x-1)+k;}',(b'recurse(3)',6))
    result(b'function many(){'+b''.join(b'let k%d=%d;'% (i,i) for i in range(7))+b'return k6;}',(b'many()',6))
    for code in [b'let q={};q.b=q.b;',b'function f(x){let x=1;}f(2);',b'function f(){let a=[];a[1]++;}f();',
                 b'function f(){const y=1;y++;}f();',b'function f(){let a=1;}f();let b=a;',
                 b'function f(){'+b''.join(b'let k%d=%d;'% (i,i) for i in range(8))+b'}f();',
                 b'let x={'+b''.join(b'k%d:1,'%i for i in range(10))+b'};x.z=4;']:
        assert script(code) is None,code
    assert script(target+b'.innerText="Example";')==prefix+b'Example'+suffix
    sample=b'<p id="num" class="cold">OK</p>'
    for quote in [b"'",b'"']:
        op=target+b'.setAttribute('+quote+b'class'+quote+b',"warm");'
        assert test(sample+b'<script>'+op+b'</script>')==sample.replace(b'cold',b'warm')
        assert test(sample+b'<script>'+op.replace(b'class',b'href')+b'</script>') is None
    print('PASS dynamic fields, local bindings, recursive scopes, innerText and class-only setAttribute')
    tree=b'''const m={"route":{cities:['Dhaka', {name:"Kolkata", times:[2,5]}, true, null, false]}};
    let a=m.route.cities; a[1].times[0]+=3; m['route'].cities[1].fare=9;'''
    assert script(tree+setter+b"a[0]+' '+a[1].name+' '+m.route.cities[1].times[0]+' '+a[2]+' '+a[3]+' '+a[4];")==prefix+b'Dhaka Kolkata 5 true null false'+suffix
    result(tree+b'function bill(t,i){return t.fare*t.times[i];}',(b'bill(a[1],0)',45))
    assert script(tree+b'a.push({city:"Paris"});let p=a.pop();a[0]=p.city;'+setter+b'm.route.cities[0];')==prefix+b'Paris'+suffix
    for k in range(60):
        result(b'let m={d:[1,{a:[3,%d]}]};m.d[1].a[0]+=m.d[1].a[1]'%k,(b'm.d[1].a[0]',k+3))
    for invalid in [b'm.route.cities[1].times[2]++;',b'a[1].name*=4;',b'a[2].s=1;',b'a[3][0]++;',b'a[0]++;',b'let t='+b'['*13+b'1'+b']'*13+b';']:
        assert script(tree+invalid) is None,invalid
    print('PASS nested objects, mixed arrays, 60 nested updates, aliases, typed push/pop, arguments and 6 refusals')
    churn=b'let keep=[{x:77}];keep.push(keep);function recycle(n){let q=[{i:n}];q.push(q);}let i=0;while(i<320){recycle(i);i++;}'
    result(churn,(b'keep[1][0].x+i',397))
    runs,freed=struct.unpack_from('<II',t.mem,RUNS)
    assert runs>=19 and freed>=600,(runs,freed)
    print('PASS reachable cycle preserved, unreachable cycles reclaimed',freed,'cells across',runs,'collections')
    root=b'<body><div id="root"><div>Old</div></div></body>'
    add=b"document.getElementById('root').appendChild(p);"
    new=b"const p=document.createElement('p');"
    label=b"p.id='line';p.className='route';const t=document.createTextNode('City');p.appendChild(t);"
    def with_nodes(code):
        return test(root+b'<script>'+code+b'</script>')
    out=with_nodes(new+label+add+b"p.textContent+=' map';")
    assert out==root.replace(b'Old</div>',b'Old</div><p id="line" class="route">City map</p>'),out
    assert test(b'<body><script>'+new+b"p.textContent='New';document.body.appendChild(p);</script></body>")==b'<body><p>New</p></body>'
    assert with_nodes(tree+new+b"p.textContent=a[1].name;"+add)==root.replace(b'Old</div>',b'Old</div><p>Kolkata</p>')
    for tag in (b'h2',b'p',b'span',b'section',b'div',b'li'):
        src=new.replace(b"'p'",b"'"+tag+b"'")+b"p.innerText='X';"+add
        assert b'<'+tag+b'>X</'+tag+b'>' in with_nodes(src)
    assert with_nodes(new+add+add)==with_nodes(new+add)
    for code in (new+b'p.appendChild(p);',new+b"p.className='a b';",
                 new+b"p.id='a<';",new+b"p.innerText='<b>';",
                 b"let x=document.createElement('script');x.innerHTML='unsupported';",b"let x=document.createElement('img');",
                 new+b"p.textContent='"+b'x'*357+b"';",new+b"document.body.appendChild(missing);"):
        assert with_nodes(code) is None,code[:40]
    assert with_nodes(new+b"p.textContent='"+b'x'*356+b"';"+add) is not None
    print('PASS element and text creation, nested parents, handle edit, inline body, 6 tags, 356-byte limit, reinsertion and 8 refusals')
    acquire=b"const r=document.getElementById('root');const a=r.firstChild;const t=a.firstChild;"
    change=acquire+new+b"p.textContent='Boat';r.insertBefore(p,a);const prev=a.previousSibling;const next=prev.nextSibling;const par=next.parentNode;par.removeChild(next);p.appendChild(next);t.textContent='River';"
    assert with_nodes(change)==root.replace(b'<div>Old</div>',b'<p>Boat<div>River</div></p>')
    assert with_nodes(change+b"const end=r.lastChild;end.remove();r.appendChild(a);")==root.replace(b'Old',b'River')
    assert with_nodes(acquire+b'a.appendChild(r);') is None
    assert with_nodes(acquire+b'r.removeChild(t);') is None
    assert with_nodes(acquire+new+b'r.insertBefore(p,t);') is None
    assert with_nodes(acquire+b"a.className='cool';")==root.replace(b'<div>Old',b'<div class="cool">Old')
    assert with_nodes(acquire+new+b"r.prepend(p);const el=r.children[1];el.id='two';r.replaceChild(p,el);p.append(t);")==root.replace(b'<div>Old</div>',b'<p>Old</p>')
    assert with_nodes(acquire+b"const c=a.childNodes[0];c.textContent=r.children.length+a.childNodes.length+c.nodeType;")==root.replace(b'Old',b'5')
    assert with_nodes(acquire+b"r.replaceChildren('Done');")==root.replace(b"<div>Old</div>",b"Done")
    assert with_nodes(acquire+b"let x=r.children[2];") is None
    print('PASS childNodes and children lengths, indexing, nodeType, attribute insertion, prepend and replaceChild')
    assert with_nodes(acquire+churn+b"t.textContent='Alive';")==root.replace(b'Old',b'Alive')
    assert script(b"let s=['kept'];let alias=s[0];function make(){let x=['abcdefghi'];}let i=0;while(i<400){make();i++;}"+setter+b"alias+s[0];")==prefix+b'keptkept'+suffix
    print('PASS live parsed tree, reordering, move across parents, detached handle, cycle and foreign-child refusal, compacted string aliases')
    # Cross-check each intermediate projection with an independent ordered list.
    nodes=b''.join(b"const p%d=document.createElement('p');p%d.textContent='%d';"%(i,i,i) for i in range(8))
    code=acquire+nodes+b'r.removeChild(a);'
    order=[]
    rng=random.Random(44130)
    for step in range(100):
        n=rng.randrange(8)
        if n in order:order.remove(n)
        pos=rng.randrange(len(order)+1)
        if pos==len(order):
            code+=b'r.appendChild(p%d);'%n
        else:
            code+=b'r.insertBefore(p%d,p%d);'%(n,order[pos])
        order.insert(pos,n)
        expected=b''.join(b'<p>%d</p>'%i for i in order)
        assert with_nodes(code)==root.replace(b'<div>Old</div>',expected),step
    # Document, default style element/text, body and div use five slots.
    for count in [250,251,252,600,1019,1020,1536,2043,2044]:
        doc=b'<body><div id="root">'+b'<i></i>'*count+b'</div></body>'
        result_doc=test(doc+b"<script>let z=document.getElementById('root');</script>")
        if count<=2043:
            assert result_doc==doc and struct.unpack_from('<I',t.mem,ALLOC)[0]==count+5
        else:assert result_doc is None
    print('PASS 100 ordered child projections against list oracle, 2048 live cells and rejection at 2049')
    # Expected DOM values come from the document, independently of projection.
    doc=b'<HTML><head></head><BODY><UL ID="root"><li class="base sub">One<li>Two</UL><p id="n">Old</p></BODY></HTML>'
    queries=["const r=document.getElementById('root');const e=r.firstElementChild;",
             "const e=document.querySelector('.sub');const r=e.parentElement;",
             "const r=document.querySelector('ul');const e=r.firstElementChild;",
             "const b=document.body;const r=b.firstElementChild;const e=r.firstElementChild;",
             "const h=document.documentElement;const r=h.lastElementChild.firstElementChild;const e=r.firstElementChild;"]
    values={'r.tagName':'UL','r.id':'root','e.nodeName':'LI','r.childElementCount':'2',
            'e.className':'base sub','e.getAttribute("class")':'base sub','r.hasAttribute("class")':'false',
            'r.hasChildNodes()':'true','r.contains(e)':'true','e.contains(r)':'false','e.isConnected':'true',
            'e.textContent':'One','r.textContent':'OneTwo','e.nextElementSibling.textContent':'Two',
            'r.lastElementChild.previousElementSibling.localName':'li'}
    for init in queries:
        for expr,want in values.items():
            js=init+"document.getElementById('n').textContent="+expr+";"
            html=test(doc+b'<script>'+js.encode()+b'</script>')
            assert html and b'<li class="base sub">One</li><li>Two</li>' in html
            assert b'<p id="n">'+want.encode()+b'</p>' in html,(expr,want,html)
    src=b'<div id=root><p>A<b>B</b>C</p><p>D</p></div>'
    begin=b"const r=document.getElementById('root');"
    for deep,copy in [(b'true',src),(b'false',b'<div id=root></div>')]:
        js=begin+b"const c=r.cloneNode("+deep+b");const f=document.createDocumentFragment();f.appendChild(c);r.appendChild(f);"
        assert test(src+b'<script>'+js+b'</script>')==src[:-6]+copy+b'</div>'
    for body,expected in [(b'<p>A<p>B',b'<p>A</p><p>B</p>'),(b'<dl><dt>A<dd>B</dl>',b'<dl><dt>A</dt><dd>B</dd></dl>'),
                          (b'<table><tr><td>A<td>B<tr><td>C</table>',b'<table><tbody><tr><td>A</td><td>B</td></tr><tr><td>C</td></tr></tbody></table>')]:
        out=test(b'<div id=root>'+body+b'</div><script>'+begin+b"r.append('!');</script>")
        assert out==b'<div id=root>'+expected+b'!</div>',out
    for tag,uri in [(b'svg',b'2000/svg'),(b'math',b'1998/Math/MathML'),(b'article',b'1999/xhtml')]:
        markup=b'<div id=root><'+tag+b'><title>x</title></'+tag+b'></div>'
        out=test(markup+b'<script>'+begin+b"const e=r.firstElementChild.firstElementChild;r.textContent=e.namespaceURI;</script>")
        assert out==b'<div id=root>http://www.w3.org/'+uri+b'</div>',out
    print('PASS SVG, MathML and XHTML namespaceURI')
    print('PASS HTML cases',len(values)*len(queries),'reader comparisons, shallow/deep cloning, fragment transfer and optional ends')
    # Compare typed array operations to a separate sequence model.
    rng=random.Random(44_015)
    for i in range(120):
        values=[rng.randrange(1,200) for _ in range(rng.randrange(1,59))]
        x=rng.randrange(1,200)
        start,end=rng.randrange(-70,70),rng.randrange(-70,70)
        idx=rng.randrange(-len(values),len(values))
        selected=values[start:end]
        code=f"let a={values};let b=a.slice({start},{end});let v=a.at({idx});a.reverse();let n=a.unshift({x});let h=a.shift();".encode()
        calc=values[idx]+len(selected)+values[-1]+values[0]+len(values)+1+x
        if selected:
            result(code,(b'v+b.length+a[0]+a.at(-1)+n+h+b.at(-1)',calc+selected[-1]))
        else:
            result(code,(b'v+b.length+a[0]+a.at(-1)+n+h',calc))
    result(b'const q={n:4};let a=[q];let b=a.slice();b[0].n++;',(b'q.n',5))
    for word in ('Hello','বাংলা','A😀B','কলকাতা 😀',''):
        result(f"let x='{word}'".encode(),(b'x.length',len(word.encode("utf-16-le"))//2))
    for bad_op in (b'let a=[];a.shift();',b'let a=[1];let k=a.at(-2);',full+b'a.unshift(2);'):
        assert script(bad_op) is None
    print('PASS 120 array comparisons, slice aliases, 5 UTF-16 length cases and 3 refusal cases')
    doc=b'<section><div id="top">'+b''.join(b'<span class="hi lo">'+str(i).encode()+b'</span>' for i in range(154))+b'</div><span class="hi">outside</span></section>'
    init=b"const r=document.querySelector('DIV#top');const list=r.querySelectorAll('span.hi.lo');const f=list[44];"
    data=b'<p id="num">?</p>'
    def trial(src,expect):
        out=test(doc+data+b'<script>'+init+src+b'</script>')
        if expect is None:assert out is None,src
        else:assert out and out.endswith(data.replace(b'?',str(expect).encode())),(src,expect,out and out[-100:])
    for i in range(154):
        trial(setter+b'list.item(%d).textContent;'%i,i)
    for src,v in [(b'list.length',154),(b'list.item(154)',''),(b'f.matches("span.lo")','true'),
                  (b'f.matches(".other")','false'),(b'f.closest("div").id','top'),(b'f.closest("aside")',''),
                  (b'r.querySelector(".hi").textContent',0),(b'list[61].textContent',61),(b'r.querySelectorAll("*").length',154)]:
        trial(setter+src+b';',v)
    churn=b'function churn(x){let p=[x];}let i=0;while(i<80){churn(i);i++;}'
    trial(setter+b"''+list.item(154);",'null')
    trial(setter+b"list.item(154)+'!';",'null!')
    trial(b'let all=document.querySelectorAll("span.hi");'+setter+b'all.length;',155)
    trial(b'r.replaceChildren("Done");'+churn+setter+b'list[152].textContent;',152)
    trial(b'f.remove();'+setter+b'list[44].isConnected;','false')
    for src in [b'list.push(2);',b'list[0]=f;',b'let x=r.querySelectorAll(".");',b'let x=f.matches("div > > span");']:
        trial(src,None)
    trial(b"const live=r.getElementsByClassName('hi');const before=r.children;f.remove();"+churn+setter+b"live.length+before.length;",306)
    trial(b"const live=r.childNodes;const k=r.children;f.remove();r.prepend(f);"+churn+setter+b"live.item(0).textContent+' '+k[1].textContent;",'44 0')
    trial(b"let live=r.getElementsByTagName('*');r.remove();"+churn+setter+b"live.item(150).textContent;",150)
    trial(b"let items=r.children;r.replaceChildren('Done');"+churn+setter+b"items.length;",0)
    trial(b"let items=r.children;"+setter+b"items[items[0].nodeType].textContent;",1)
    trial(setter+b'f.closest("section > div").id;', 'top')
    trial(setter+b'r.querySelectorAll("span'+b'.hi'*15+b'").length;',154)
    for src in [b'let x=r.children;x[0]=f;', b'let x=r.children;x.reverse();',
                b'let x=r.querySelectorAll("span'+b'.hi'*16+b'");',
                b'let x=f.matches("span,");',b'let x=f.matches(">span");',
                b'let x=f.matches("span:missing");', b'let x=f.matches("span + ");']:
        trial(src,None)
    print('PASS live views after detach, reordering, replacement and GC, nested index, closest, 16 terms and 7 refusals')
    print('PASS 154 NodeList positions, scoped queries, detach, GC, immutability and invalid selectors')
    pi=b'<div id="top"><?event first?></div>'
    for expr,want in [('target','event'),('nodeType','7'),('data','first'),('nodeName','event')]:
        out=test(pi+data+b'''<script>const r=document.getElementById("top");const p=r.firstChild;'''+setter+b'p.'+expr.encode()+b';</script>')
        assert out and out.endswith(data.replace(b'?',want.encode())),(expr,out)
    print('PASS processing instruction target, nodeType, nodeName and data')
    rng=random.Random(4408)
    for i in range(256):
        x,y,z=(rng.randrange(1,500) for _ in range(3))
        js=b'const alpha = %d; let beta = %d; var delta = %d; beta = beta - delta;'%(x,y,z)
        js+=setter+b'"Count " + ((alpha + 2) * beta + 12 / 3) + " items";'
        want=b'Count %d items'%((x+2)*(y-z)+4)
        assert script(js,b'x'*(i%89))==prefix+want+suffix,i
    assert script(b'let n=5; n++; n+=2; n*=3; n--; n-=7;'+setter+b'n')==prefix+b'16'+suffix
    print('PASS ++, --, +=, -=, *= on a mutable binding')
    print('PASS 256 independent arithmetic and text checks, growth and shrink, operator precedence and negative results')
    assert script(b"// note\ndocument.querySelector('#num').textContent=4+3*8")==prefix+b'28'+suffix
    assert script(setter+b'1;'+setter+b'"New text";')==prefix+b'New text'+suffix
    assert script(setter+'"নদীর ধারে"'.encode())==prefix+'নদীর ধারে'.encode()+suffix
    assert script(b'const n=7;</script><script>'+setter+b'n*2;')==prefix+b'14'+suffix
    assert test(b'<!-- <img src="/ignore"> --><p>Here</p>')==b'<p>Here</p>'
    print('PASS querySelector ID, two updates, Bengali UTF-8, cross-script state and comments')
    for x in range(-30,31):
        for op,truth in [('>',x>2),('<',x<2),('>=',x>=2),('<=',x<=2),('===',x==2),('!==',x!=2),('==',x==2),('!=',x!=2)]:
            js=('let n=%d;function move(){if(n %s 2){n+=3;}else{n-=4;}}move();'%(x,op)).encode()
            assert script(js+setter+b'n;')==prefix+str(x+(3 if truth else -4)).encode()+suffix,(x,op)
    assert script(b'let n=-7; if(n%3===-1){if(1){'+setter+b'"{ok}";}}')==prefix+b'{ok}'+suffix
    for n in range(25):
        code=b'let i=0;let sum=0;while(i<%d){i++;if(i%%2===0){sum+=i;}}'%n
        assert script(code+setter+b'sum;')==prefix+str(sum(range(2,n+1,2))).encode()+suffix
    assert script(b'while(1){}') is None
    assert script(b'if(1){let n=2;}') is not None
    assert script(b'if(1){let n=2;}n++;') is None
    print('PASS 25 loop sums, empty infinite loop stopped, block declaration accepted and leakage refused')
    assert script(b'function spin(){spin();} spin();') is None
    assert script(b'if(1){') is None
    assert script(b'let a=4%0;') is None
    print('PASS 488 comparison and named function cases, nested blocks, signed remainder, recursion and malformed input refusal')
    loaded=b'<script>document.addEventListener("DOMContentLoaded",()=>{'+setter+b'19;});</script>'
    assert test(loaded+prefix+b'old'+suffix)==prefix+b'19'+suffix
    print('PASS deferred DOMContentLoaded resolves a target after the registering script')
    listen=b'document.getElementById("num").addEventListener('
    for callback in (b'()=>{n++;}',b'function (){n++;}',b'step'):
        assert script(b'let n=1;function step(){n++;}'+listen+b'"click",'+callback+b');') is not None
        assert struct.unpack_from('<I',t.mem,HANDLER_COUNT)[0]==2
        assert t.mem[LISTENERS+1024+80:LISTENERS+1024+84]==b'n++;'
    assert script((listen+b'"click",()=>{a++;});')*9) is None
    print('PASS copied named, anonymous and arrow callbacks plus registration limit')
    bad=[b'a=1;',b'let a=a;',b'const n=1;n=2;',b'let a=2;let a=3;',b'let n=2147483647+1;',
         b'let x=4/0;',b'var x=3/2;',b'var a=2*2147483647;',b'let n=2+;',b'const a=1;var missing=;',
         b'let x='+b'('*13+b'1'+b')'*13,b'let extremelylongname=1;',b'let a=1;'+b'a++;'*STEPS6,
         b''.join(b'let v%d=1;'%i for i in range(33)),setter+b'unknown',setter+b'"<em>x</em>"',
         setter+b'"'+b'x'*1024+b'"',setter+b'"unfinished',setter.replace(b'num',b'none')+b'7']
    for item in bad:assert script(item) is None,item[:64]
    print('PASS',len(bad),'rejections including missing targets, invalid declarations, overflow, excessive nesting and string bounds')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    suite()
