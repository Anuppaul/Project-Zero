"""Run the signed passive HTML engine locally with transport edges disabled."""
from script44ae3 import *
from audit44ae3 import regression,SignedView
from layout44ae3 import PASSIVE

def check():
    from extent44ae3 import unpack
    assert unpack(release()[1][NAME]).count(interpreter())==1
    with patch.object(regression,'document',document),patch.object(regression,'sign44e',SignedView),patch.object(regression,'program',program):
        layout=regression.native()
        t=Test(emit,['unit'])
        def render(body,passive=True):
            t.put(FOCUS,bytes(0x5000))
            t.put(PATH,b'/index\0')
            t.put(END,struct.pack('<I',len(body)));t.put(HTML,struct.pack('<Q',t.base+HTTP))
            off=0x200000+HTTP
            t.arena[off:off+len(body)+64]=body+bytes(64)
            if t.run('unit')==-1:return None
            n=struct.unpack_from('<I',t.mem,END)[0]
            assert struct.unpack_from('<I',t.mem,PASSIVE)[0]==int(passive)
            return t.arena[0x100000:0x100000+n]
        intro=b'<head><title>Island</title><script nonce="abc">broken(<a href="/fake">no</a>)</script></head>'
        page=intro+b"""<body><style>.x{display:block}</style><!-- comment --><template>secret</template>
        <a href="https://example.org/items?a=1&amp;b=2">News</a>
        <FORM action='/find' method=GET><input type=hidden name=h><input type=search name=q>
        <button type="submit">Find</button></FORM><p>&#2476;&#2494;&#2434;&#2482;&#2494;</p></body>"""
        doc=render(page)
        assert all(v not in doc for v in (b'broken',b'/fake',b'comment',b'secret',b'name="h"',b'.x{'))
        assert all(v in doc for v in (b'<h1>Island</h1>',b'?a=1&b=2"',b'<form action="/find">',b'<input name="q"',b'<button>Find</button>','বাংলা'.encode()))
        assert layout.run(doc)>0
        print('PASS title, quoted and bare fields, button, Bengali, URL entity, inert content and native paint')
        for bad in [b'action="//foreign.test/"',b'action="https://foreign.test/"',b'action="/x" method=post',b'action="relative"',b'action=""']:
            assert b'<form ' not in render(intro+b'<body><form '+bad+b'><input name="q"></form></body>')
        for url in (b'/"x',b'/<x',b'/\t',b'/a b',b'/'+b'a'*314):
            assert b'<a href=' not in render(intro+b"<a href='"+url+b"'>Label</a>")
        assert b'a'*313 in render(intro+b'<a href="/'+b'a'*313+b'">Label</a>')
        print('PASS five refused form destinations or methods, five refused hrefs and exact 314-byte href')
        assert render(intro+b'<input name="unfinished') is None
        assert render(intro+b'<a href=') is None
        assert b'<a href=' not in render(intro+b'<!-- <a href="/">')
        assert b'untouched' in render(b'<body><p>untouched</p></body>',False)
        assert b'active' in render(b'<body><p id="box">old</p><script>document.getElementById("box").textContent="active";</script></body>',False)
        for tag in (b'<script src="/lib/jquery.min.js">',b"<script defer src='jquery-3.7.1.js'>"):
            old=b'<body><p>Readable</p>'+tag+b'</script><script defer src="/app.js"></script></body>'
            assert b'Readable' in render(old)
        clean=b'<p id="out">jquery.min.js</p><script defer>document.getElementById("out").textContent="changed";</script>'
        assert b'changed' in render(clean,False)
        print('PASS two unsupported library paths retained HTML, ordinary text did not disable scripts')
        print('PASS clipped tag refusals, unclosed comment, ordinary HTML and active script after passive mode')
if __name__=='__main__':check()
