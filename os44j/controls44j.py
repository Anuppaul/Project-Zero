"""Second-pass controls. Only numeric action IDs leave the document through paint records."""
from layout44j import *
from scroll44h import LongList,doc
import pixels44d

def inflate():
    # Valid scanlines require at most 640 KiB + 4096 filter bytes. Reserve
    # the last 64 KiB for live form values, bindings and the navigation URL.
    raw=original_inflate()
    for op in ['4a8d0439 483d','4a8d0c38 4881f9','4981ff']:
        pattern=bytes.fromhex(op+d(0x100000))
        assert raw.count(pattern)==1
        raw=raw.replace(pattern,bytes.fromhex(op+d(0xf0000)))
    return raw
original_inflate=pixels44d.inflate

class Controls(LongList):
    def h(self,s):
        if s=='3ce0' and 'character' in self.labels and 'blank' not in self.labels:
            # Map common UTF-8 typographic punctuation onto available glyphs.
            super().h('3ce2');self.r('0f85','utf_j')
            super().h('807e0180');self.r('0f85','bad')
            super().h('8a4602')
            for low,out in ((0x92,45),(0x93,45),(0x94,45),(0x98,39),(0x99,39),(0x9c,34),(0x9d,34),(0xa2,42)):
                tag='fold_'+str(low)
                super().h('3c%02x'%low);self.r('0f85',tag)
                super().h('4989b424a0000000 4883c602 b0%02x'%out);self.r('e9','checkbyte')
                Bytes.l(self,tag)
            self.r('e9','bad')
            Bytes.l(self,'utf_j')
        if s=='8a16 80fa22' and 'attr' in self.labels and 'quote' not in self.labels:
            # Permit bare values of inert attributes only. Never reinterpret
            # credentials, method or a URL as an absent attribute.
            for name in ('name','lang','charset','align','dir','width','height','border','size','n'):
                super().h('41817c2430'+doc.key(name));self.r('0f84','bare_j')
            self.r('e9','strict_j')
            Bytes.l(self,'bare_j')
            super().h('803e22');self.r('0f84','strict_j')
            super().h('803e27');self.r('0f84','strict_j')
            Bytes.l(self,'bare_char_j');super().h('4c39fe');self.r('0f83','bad')
            super().h('803e20');self.r('0f86','attr')
            super().h('803e3e');self.r('0f84','open')
            super().h('48ffc6');self.r('e9','bare_char_j')
            Bytes.l(self,'strict_j')
        super().h(s)
        if s=='4c89ef 31c0 6a2059 f348ab 498d7c2430 6a0859 f348ab':
            super().h('498dbc2400010000 6a0e59 f348ab')

    def l(self,n):
        super().l(n)
        def mark(name):Bytes.l(self,'ui_'+name)
        def br(c,name):self.r('0f'+c,'ui_'+name)
        def go(name):self.r('e9','ui_'+name)
        h=self.h
        if n=='tag':
            # Optional ends before the next definition or block. Leave the
            # cursor at '<' so both passes process the next token normally.
            h('418b4500 3d'+doc.key('dt'));br('84','description')
            h('3d'+doc.key('dd'));br('84','description')
            h('3d'+doc.key('p'));br('85','ordinary')
            for seq in (b'p>',b'dl',b'h1',b'h2',b'ul',b'ol',b'/b',b'/d'):
                h('0fb75601 81ca20200000 81fa'+d(int.from_bytes(seq,'little')|0x2020));self.r('0f84','finishbox')
            go('ordinary')
            mark('description')
            for seq in (b'dt>',b'dd>',b'/dl'):
                h('8b5601 81e2ffffff00 81ca20202000 81fa'+d(int.from_bytes(seq,'little')|0x202020));self.r('0f84','finishbox')
            mark('ordinary')
        if n=='open':
            h('41817d00'+doc.key('nextid'));br('85','not_nextid')
            h('41c7453801000000')
            mark('not_nextid')
        if n=='close':
            h('41817d00'+doc.key('a'));br('84','regular_close')
            h('0fb74601 0c20 3d613e0000');br('85','regular_close')
            h('4883c603');self.r('e9','scan')
            mark('regular_close')
        if n=='matched':
            for i,name in enumerate(('onclick','action','name','method','type','href','placeholder')):
                h('41817c2430'+doc.key(name));br('85',name)
                h('4989bc24'+d(0x100+16*i)+'4989b424'+d(0x108+16*i))
                mark(name)
        if n=='not_anchor':
            h('4183bc248001000000');br('84','done')
            h('418b4500')
            for name in ('form','input','button','a'):
                h('3d'+doc.key(name));br('84','is_'+name)
            go('done')
            # RDX indexes the attribute pair. ECX holds the action kind.
            mark('is_form')
            h('4183bc24'+d(FORM)+'00');self.r('0f85','bad')
            h('6a0459 6a105a');go('record')
            mark('is_input')
            # Unsupported input types must never turn into a visible, submitted
            # text field. Accept omitted type or a complete quoted text value.
            h('498bb42440010000 4885f6');br('84','text_type')
            h('813e74657874');self.r('0f85','bad')
            h('8a46ff 384604');self.r('0f85','bad')
            mark('text_type');h('6a0259 6a205a');go('record')
            mark('is_button');h('31d2 6a0159 4983bc240001000000');br('85','record')
            h('498bb42440010000 4885f6');br('84','submit_type')
            h('813e62757474');br('85','submit_j')
            h('66817e046f6e');br('85','done')
            h('8a46ff 384606');br('85','done')
            go('record')
            mark('submit_j')
            h('813e7375626d');br('85','done')
            h('66817e046974');br('85','done')
            h('8a46ff 384606');br('85','done')
            mark('submit_type')
            h('4183bc24'+d(FORM)+'00');br('84','record')
            h('6a0359');go('record')
            mark('is_a')
            # The book and search retain their own destination indices.
            h('4183bc24'+d(SCAN+FOCUS+8)+'01');br('85','done')
            h('498b542458 4885d2');br('84','done')
            h('31c9 6a505a')
            mark('record')
            h('418b8424'+d(ACTION_N)+'83f8'+format(MAX_FIELDS,'02x'));self.r('0f83','bad')
            h('89c3 c1e306 498dbc1c'+d(ACTIONS)+'ffc0 41898424'+d(ACTION_N))
            h('83f904');br('85','attach')
            h('41898424'+d(FORM));go('save')
            mark('attach');h('83c03f 41894534')
            mark('save');h('890f 418b8424'+d(FORM)+'894704')
            h('498b841400010000 48894708 498b841408010000 48894710')
            for a,b in [(0x40,24),(0x140,32),(0x130,40),(0x160,48),(0x168,56)]:
                h('498b8424'+d(a)+'488947%02x'%b)
            mark('done')
        if n=='finishbox':
            h('41817d00'+doc.key('form'));br('85','keep')
            h('41c78424'+d(FORM)+d(0))
            mark('keep')
        if n=='next_node':
            h('498bb42480000000 41817d00'+doc.key('input'));br('85','normal')
            for offset in ('4183bc248001000000','41837d6001'):
                h(offset);self.r('0f84','finishbox')
            h('418b4534 83e840 83f8'+format(MAX_FIELDS,'02x'));self.r('0f83','bad')
            h('89c3 c1e306 498dbc2480020000 498db41c'+d(SCAN+VALUES))
            h('8b0e 83f92f');self.r('0f87','bad')
            h('4883c604 85c9');br('85','text')
            h('83c040 413b8424'+d(SCAN+FOCUS));br('84','cursor')
            h('498bb41c'+d(ACTIONS+48)+'4885f6');br('84','empty')
            h('498b8c1c'+d(ACTIONS+56)+'4829f1');br('84','empty')
            h('83f92f');self.r('0f87','bad')
            h('f3a4');go('render')
            mark('empty');h('b02d aa');go('render')
            mark('text');h('f3a4 83c040 413b8424'+d(SCAN+FOCUS));br('85','render')
            mark('cursor');h('b07c aa')
            mark('render');h('c6073c 498db42480020000');self.r('e8','paragraph');h('498bb42480000000');self.r('e9','finishbox')
            mark('normal')

def document():
    from edges44j import compact
    with compact(),patch.object(doc,'LIST',0x1b0000),patch.object(doc,'Bytes',Controls),patch.object(pixels44d,'inflate',inflate):
        return doc.document()
