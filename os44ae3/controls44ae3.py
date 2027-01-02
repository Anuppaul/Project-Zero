"""Second-pass controls. Only numeric action IDs leave the document through paint records."""
from layout44ae3 import *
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
    def inline_runs(self):
        # RDI points at a newly measured run in the private list. Compare
        # siblings in the same formatting context. Grid, flex, centered and
        # decorated boxes retain their independently computed geometry.
        h=self.h
        def mark(name):Bytes.l(self,'row_'+name)
        def br(c,n='done'):self.r('0f'+c,'row_'+n)
        h('41837d5c00');br('85','reset')
        h('4c89ea 41817d00'+doc.key('a'));br('85','parent')
        h('49837d2800');br('85','reset')
        h('41837d4800');br('85','reset')
        h('4881ea00010000')
        mark('parent');h('837a6002');br('83','reset')
        h('8b4204 41878424d0010000 85c0');br('84')
        h('3b4204');br('85')
        h('41837c241401');br('86')
        h('837f8002');br('85')
        h('8b4774 0b47f4');br('84')
        h('8b4710 3b4790');br('85')
        h('034788 3b4708');br('85')
        h('8b4f84 034ff8 807f282f');br('86','tight')
        h('83c106')
        mark('tight');h('8b4704 03470c 29c8');br('86')
        h('3b4778');br('82')
        h('894f04 89470c 8b47f8 89478c 8b4790 294708 41294520')
        self.r('e9','line')
        mark('reset');h('41c78424d001000000000000')
        mark('done');h('41837d5c00')

    def h(self,s):
        if s=='8907 894f04':
            from cascade44ae3 import selector
            selector(self)
            return
        if s=='41bb05000000':s='41bb78000000'
        if s=='4489d9 83c108':s='4489d9 81c180000000'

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
        if s=='4189442430':
            super().h('3d'+doc.key('multiple'));self.r('0f85','no_multi_w')
            super().h('41c784247001000001000000')
            Bytes.l(self,'no_multi_w')
        if s=='8a16 80fa22' and 'attr' in self.labels and 'quote' not in self.labels:
            # Bare id and class use the same identifier scanner as the
            # selector pass. Keep the terminating delimiter for attr.
            for name,off in [('id',64),('class',72)]:
                super().h('41817c2430'+doc.key(name));self.r('0f85','not_bare_'+name)
                for q in ('22','27'):
                    super().h('803e'+q);self.r('0f84','strict_j')
                super().h('49897424%02x'%off);self.r('e8','ident')
                super().h('85c0');self.r('0f84','bad')
                self.r('e9','attr')
                Bytes.l(self,'not_bare_'+name)
            # Store whole unquoted control spans. The delimiter belongs
            # to the outer scanner and must remain unconsumed.
            for field,offset in [('name',0x120),('type',0x140),('enctype',0x160)]:
                other='bare_other_'+field
                super().h('41817c2430'+doc.key(field));self.r('0f85',other)
                for c in ('22','27'):
                    super().h('803e'+c);self.r('0f84','strict_j')
                super().h('4989b424'+d(offset))
                Bytes.l(self,'bare_scan_'+field)
                super().h('4c39fe');self.r('0f83','bad')
                super().h('803e20');self.r('0f86','bare_end_'+field)
                super().h('803e3e');self.r('0f84','bare_end_'+field)
                super().h('48ffc6');self.r('e9','bare_scan_'+field)
                Bytes.l(self,'bare_end_'+field)
                super().h('4989b424'+d(offset+8));self.r('e9','attr')
                Bytes.l(self,other)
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
        if s=='895f1c 418bc1 0faf4718 c1e805 894778 41837d5c00':
            self.inline_runs()
        if s=='4c89ef 31c0 6a2059 f348ab 498d7c2430 6a0859 f348ab':
            super().h('498dbc2400010000 6a1059 f348ab')

    def l(self,n):
        super().l(n)
        def mark(name):Bytes.l(self,'ui_'+name)
        def br(c,name):self.r('0f'+c,'ui_'+name)
        def go(name):self.r('e9','ui_'+name)
        h=self.h
        if n=='compute':
            # Save the element's id and class spans by open stack depth.
            h('4c89e8 4c29e0 48c1e804 498b542440 49899404005a0000')
            h('498b542448 49899404085a0000')
        if n=='cascade':
            from cascade44ae3 import cascade
            cascade(self)
        if n=='tag':
            # Preserve the exact opening position, including for anonymous
            # controls. Form method is unused on input and click records.
            h('488d4601 49898424'+d(0x1d8))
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
            for key in ('enctype','value'):
                h('41817c2430'+doc.key(key));br('85','attr_'+key)
                h('4989bc2460010000 4989b42468010000')
                mark('attr_'+key)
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
            h('8b06 0d20202020 3d66696c65');br('85','maybe_hidden_w')
            h('488d4604 493b842448010000');self.r('0f85','bad')
            h('6a0559 6a205a');go('record')
            mark('maybe_hidden_w');h('3d68696464');br('85','maybe_text_w')
            h('66817e04656e');self.r('0f85','bad')
            h('488d4606 493b842448010000');self.r('0f85','bad')
            h('6a0659 6a205a');go('record')
            mark('maybe_text_w');h('3d74657874');self.r('0f85','bad')
            h('488d4604 493b842448010000');self.r('0f85','bad')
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
            h('833f05');br('85','other_kind_w')
            h('418b842470010000 894728')
            mark('other_kind_w')
            h('8b07 ffc8 83f801');br('87','done')
            h('498b8424'+d(0x1d8)+'498d9424'+d(previous.SOURCE)+'4829d0 48894728')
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
            h('4183bc1c'+d(ACTIONS)+'06');br('85','visible_w')
            h('498bb42480000000');self.r('e9','finishbox')
            mark('visible_w')
            h('4183bc1c'+d(ACTIONS)+'05');br('85','edit_w')
            h('48b8'+b'Choose f'.hex()+'48ab b8'+b'ile<'.hex()+'ab 48ffcf');go('render')
            mark('edit_w')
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
    from edges44ae3 import compact
    with compact(),patch.object(doc,'LIST',0x1b0000),patch.object(doc,'Bytes',Controls),patch.object(pixels44d,'inflate',inflate):
        return doc.document()
