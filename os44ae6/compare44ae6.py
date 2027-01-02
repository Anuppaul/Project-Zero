"""External reference checks on actual native links, never used inside Zero OS."""
from script44ae6 import Test,emit,struct,FOCUS,END,PATH,HTML,HTTP,VARS,POOL,TAGS,TREE_LINKS,CELLS
from sign44ae6 import release,NAME
from js44ae6 import interpreter
from extent44ae6 import unpack
import html5lib,sys

cases={
    'uppercase': '<SECTION><P>Day</P></SECTION>',
    'omitted paragraphs': '<p>North<p>South',
    'block closes paragraph': '<p>A<div>B</div>',
    'optional list items': '<ul><li>One<li>Two</ul>',
    'nested list': '<ul><li>B<ul><li>C<li>D</ul><li>E</ul>',
    'definition list': '<dl><dt>A<dd>B<dt>C<dd>D</dl>',
    'option siblings': '<select><option>A<option>B</select>',
    'line break': '<p>A<br>B</p>',
    'quoted bracket': '<span title="a > b">C</span>',
    'inline formatting': '<p>A<b>B<em>C</em></b>D</p>',
    'unicode text': '<section>কলকাতা</section>',
    'explicit sections': '<table><tbody><tr><td>A<td>B<tr><td>C</tbody></table>',
    'implied table body': '<table><tr><td>A</table>',
    'foster parenting': '<table>X<tbody><tr><td>Y</table>',
    'formatting reconstruction': '<b>one<i>two</b>three</i>',
    'character references': '<p>A &amp; B &#x2192; C</p>',
    'foreign content': '<svg><title>River</title></svg>',
    'comment nodes': '<section><!--mark--><p>A</p></section>',
    'stray end tag': '<p>A</bogus>B</p>',
    'void siblings': '<hr><input><br><span>Hi</span>',
    'mixed case': '<dIv DaTa-n=1><P>One<span>two</span></DIv>',
    'ignored slash on nonvoid': '<section/>Text',
    'formatting attributes': '<strong>A<em class="ab">B</strong>C</em>',
    'numeric and named': '<p>&copy; &#65; &#x09AC; &#x1F600; &lt; &euro; &NotEqualTilde; &unknown;</p>',
    'invalid scalar': '<p>&#xD800; &#0; &#999999999999;</p>',
    'embedded comments': 'A<!--B--><!--C-->D',
    'math tokens': '<math><mi>x</mi><mo>+</mo><mn>1</mn></math>',
    'nested rows': '<table><tr><th>A<th>B<tr><td>C<td>D</table>',
    'formatting across block': '<p><b>one</p>two</b>',
    'implied column group': '<table><col><tr><td>A</table>',
    'textarea markup': '<textarea>A<b>B</textarea>',
    'implied list end in paragraph': '<ul><li><p>A<li>B</ul>',
    'broken heading': '<h1>One<h2>Two',
    'image alias': '<image src="pic.png">after',
    'implicit row': '<table><td>A<td>B</table>',
    'textarea newline': '<textarea>\nFirst line</textarea>',
}

def reference(body):
    root=html5lib.parseFragment(body,namespaceHTMLElements=False)[0]
    def walk(el):
        result=[]
        if el.text:result.append(el.text)
        for c in el:
            result.append(walk(c))
            if c.tail:result.append(c.tail)
        return (el.tag if isinstance(el.tag,str) else '#comment',tuple(result))
    return walk(root)

def check():
    t=Test(emit,['unit'])
    assert unpack(release()[1][NAME]).count(interpreter())==1
    def u(off):return struct.unpack_from('<I',t.mem,off)[0]
    def native(body):
        raw=body.encode()+b"<script>const r=document.getElementById('probe');</script>"
        t.put(FOCUS,bytes(0x5000));t.put(PATH,b'/case\0')
        t.put(END,struct.pack('<I',len(raw)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
        t.arena[0x200000+HTTP:0x200000+HTTP+len(raw)+64]=raw+bytes(64)
        if t.run('unit')!=0 or u(VARS+20)!=9:return 'refused'
        seen=set()
        def links(h):
            i,part=divmod(h-POOL,512)
            assert 0<=i<CELLS and not part and t.mem[TAGS+i]==9
            return TREE_LINKS+i*32
        def walk(h):
            assert h not in seen
            seen.add(h)
            p=links(h)
            assert u(p+20)==h
            if not u(h+8):
                value=bytes(t.mem[h+156:h+156+u(h+152)]).decode()
                if u(h+12)==5:return '#comment',(value,)
                if u(h+12)==6:return '#pi', (bytes(t.mem[h+80:h+80+u(h+144)]).decode(),value)
                return value
            result=[]
            child,prev=u(p+4),0
            while child:
                q=links(child)
                assert u(q)==h and u(q+12)==prev
                result.append(walk(child))
                prev,child=child,u(q+16)
            assert prev==u(p+8)
            prefix=['','{http://www.w3.org/2000/svg}','{http://www.w3.org/1998/Math/MathML}'][u(h+148)]
            return prefix+bytes(t.mem[h+80:h+80+u(h+144)]).decode(),tuple(result)
        return walk(u(VARS+16))
    matched=0
    print('html5lib '+html5lib.__version__ if reference.__module__==__name__ else 'Chromium snapshot','element names, child order and text under the probe root')
    for case,source in cases.items():
        doc='<div id="probe">'+source+'</div>'
        expected,actual=reference(doc),native(doc)
        if expected==actual:
            print('PASS',case)
            matched+=1
        else:print('DIFFERENCE',case,'expected',expected,'actual',actual)
    print('Matched',matched,'of',len(cases),'fragment checks. No general conformance verdict.')
    # Independently parse each name and a reproducible set of scalar
    # boundaries. Compare the actual guest record bytes, including pairs.
    from html.entities import html5
    named=['&'+name for name in sorted(html5)]
    scalars=list(range(128,160))+[0,1,9,10,31,32,65,127,160,255,256,2047,2048,0x995,0xd7ff,0xd800,0xdfff,0xe000,0xffff,65536,0x1f64f,0x10ffff,0x110000]
    for group,items in [('named',named),('numeric',['&#%d;'%x for x in scalars]+['&#x%x;'%x for x in scalars])]:
        count=0
        for value in items:
            doc='<div id="probe">a'+value+'z</div>'
            expected,actual=reference(doc),native(doc)
            if expected==actual:count+=1
            else:print('DIFFERENCE',value,repr(expected),repr(actual))
        print('PASS' if count==len(items) else 'DIFFERENCE',group,count,'of',len(items))
        if count!=len(items):matched=-1
    # Keep wider interoperability probes visible even when regression
    # acceptance is green. --strict includes these in its exit status.
    wide={
        'empty block':'<section></section>',
        'outer paragraph':'<p>A<section>B</section>C',
        'sibling forms':'<form>A</form><form>B</form>',
        'nested form':'<form>A<form>B</form>C</form>',
        'foreign name adjustment':'<svg><linearGradient></linearGradient></svg>',
        'nested formatting':'<i>A<b>B<u>C</i>D</u>E</b>',
        'legacy reference':'<p>&copy 2026</p>',
        'legacy numeric':'&#128;',
        'raw text':'<xmp>a<b>c</xmp>',
        'omitted option':'<select><option>A<option>B<option>C</select>',
        'bogus comment':'<?a?>',
        'multi-column table':'<table><tr><td>A<td>B<td>C</table>',
        'table text':'<table>left<tr><td>A</td></tr>right</table>',
        'embedded list':'<ul><li>X<ul><li>Y</ul><li>Z</ul>',
        'normalized line endings':'a\r\nb',
        'attribute case':'<Article DATA-Key="Mixed">Body</article>',
    }
    other=0
    for name,value in wide.items():
        doc='<div id="probe">'+value+'</div>'
        expected,actual=reference(doc),native(doc)
        if expected==actual:
            other+=1
            print('PASS extended',name)
        else:print('DIFFERENCE extended',name,'expected',repr(expected),'actual',repr(actual))
    print('Extended matches',other,'of',len(wide))
    print('Combined fragment matches',max(matched,0)+other,'of',len(cases)+len(wide))
    if '--matrix' in sys.argv:
        # Stress recovery separately from the curated regression set.
        # All ordered tag pairs get the same crossed end tags.
        tags='p b span em div ul li a table tr td select option h1 button form textarea main'.split()
        correct=0
        for a in tags:
            for b in tags:
                doc=f'<div id="probe"><{a}>X<{b}>Y</{a}>Z</{b}></div>'
                exp,got=reference(doc),native(doc)
                if exp==got:correct+=1
                else:print('DIFFERENCE',a,b,'expected',repr(exp),'actual',repr(got))
        print('Crossed tags',correct,'of',len(tags)**2)
        if correct!=len(tags)**2:return False
    return matched==len(cases) and other==len(wide)

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    same=check()
    if '--strict' in sys.argv and not same:raise SystemExit(1)
