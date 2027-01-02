"""Repeat the R44-E layout and codec comparisons on the v37 signed code."""
from application44af1 import program,patch,document
import audit44e as regression
import sign44af1
from extent44af1 import unpack
class SignedView:
    # The old comparison harness expects mapped bytes at file offset 256.
    @staticmethod
    def release():
        root,files=sign44af1.release()
        pkg=files[sign44af1.NAME]
        assert unpack(pkg)==program()
        return root,{sign44af1.NAME:pkg[:256]+unpack(pkg)}
def boxes(n):
    sheet='''<style>body{color:black;padding:5px}.item{color:blue}
    p{color:navy} #first{color:#abc!important} #second{color:white}
    .item{color:#127a52} div{display:grid;gap:12px;grid-template-columns:1fr 2fr}
    .hidden{display:none}</style><body><div>
    <p id="first" style="color:red">A</p><p class="intro item">B</p></div>
    <p id="second" style="color:teal">C</p><p class="hidden">D</p></body>'''
    tree='<section id="zone" class="hot"><div class="hot"><p class="intro item">A</p></div><p class="item">B</p></section><p class="item">C</p>'
    for key,expect in [('section p','110'),('section>p','010'),('section > div > p','100'),
                       ('section.hot .item','110'),('.hot.hot > p','110'),('div#zone p','000'),
                       ('#zone div p.item','100'),('p.item.intro','100'),('body p','000'),
                       ('section>p, div p','110'),('section .hot .item','100'),('section > .item','010')]:
        raw='<style>p{color:black}'+key+'{color:red}</style>'+tree
        result=[z[5] for z in n.layout(raw,610)]
        assert result==[0xff0000*int(c) for c in expect],(key,result)
    for sheet2,expect in [('.hot .item{color:red} p.item{color:blue}',0xff0000),
                          ('#zone p{color:red}.hot .item{color:blue!important}',255),
                          ('#zone p{color:red} p.item{color:blue}',0xff0000)]:
        assert n.layout('<style>'+sheet2+'</style>'+tree,610)[0][5]==expect
    print('PASS 12 selector chains and groups, 3 specificity and importance cases')
    for width in (610,536):
        a,b,c=n.layout(sheet,width)
        first=(width-22)//3
        assert (a[1],a[3],b[1],b[3])==(5,first,17+first,width-22-first)
        assert (a[5],b[5],c[5])==(0xaabbcc,0x127a52,0x8080)
        assert a[2]==b[2] and c[2]>a[2]
    assert len(n.layout('<p style="width:80px">A river of words flows east.</p>'))>1
    assert n.layout('<p style="width:50%;padding:5px">abc</p>')[0][3]==295
    assert n.layout('<p style="text-align:right">abc</p>')[0][1]>500
    assert n.layout('<p style="text-align:center">abc</p>')[0][1] in range(250,301)
    text='<p>Read <a href="/item">details</a> now.</p><p>More</p>'
    for width in (610,536):
        a,b,c,d=n.layout(text,width)
        assert a[2]==b[2]==c[2]<d[2]
        assert a[1]+a[3]<b[1] and b[1]+b[3]<c[1] and c[1]+c[3]<=width
        a,box,b,c,d=n.layout('<style>a{padding:12px;background:red}</style>'+text,width)
        assert a[2]<box[2]<b[2]<c[2]<d[2]
        a,b,c,d=n.layout(text.replace('details','additional information about this very long description').replace('Read','Read everything in this collection of river notes'),width)
        assert b[2]>a[2]
    print('PASS inline text, link boundaries, decorated links, wrapping and separate paragraphs at two widths')
    for count in (512,513,1024):
        assert n.run(b'<p>x</p>'*count)>0
        assert int.from_bytes(n.mem[4096+432:4096+436],'little')==count
    print('PASS layout accepts 512, 513 and 1024 commands')
    for data in [b'<p>broken</div>',b'<img src="other.png">',b'<img src="data:image/png;base64,AA==">',
                 b'<p>\xe0\xa6</p>',b'<div>'*29+b'x'+b'</div>'*29,b'<p>x</p>'*1025,b'a'*1048577]:
        assert n.run(data)<0
    print('PASS cascade, importance, class, ID, inline, hidden, alignment, width, grid reflow, wrapping and 7 rejections')


if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    with patch.object(regression,"document",document),patch.object(regression,'sign44e',SignedView),patch.object(regression,'program',program):
        n=regression.native()
        boxes(n)
        regression.geometry(n)
        regression.codecs(n)
        regression.compare(n)
        regression.bench(n)
