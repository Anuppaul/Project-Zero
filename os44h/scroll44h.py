"""Keep a private long display list, publish a bounded compositor snapshot."""
from web44h import *
import document44e as doc
CACHE=0x1b0000
LIMIT=(SCAN-CACHE)//128
assert doc.BINARY+0xd5400*3//4<=CACHE

class LongList(Bytes):
    def h(self,s):
        if s=='498b442460 4829f0 483d00ff0f00':s='498b442460 4829f0 483d'+d(0xd5400)
        if s=='418b442414 3d00020000':s='418b442414 3d'+d(LIMIT)
        if s=='498dbc24'+d(CACHE)+'b900200000 f348ab':
            s='498dbc24'+d(CACHE)+'b9'+d(LIMIT*16)+'f348ab'
        super().h(s)
    def l(self,n):
        super().l(n)
        if n=='laid_out':
            self.h('418b442414 41898424b0010000 b900020000 39c8 0f42c8 41894c2414')
            self.h('498db424'+d(CACHE)+'498dbc24'+d(previous.LIST)+'c1e104 f348a5')

def document():
    with patch.object(doc,'LIST',CACHE),patch.object(doc,'Bytes',LongList):
        return doc.document()

class Web(old.Web):
    def h(self,s):
        if s=='83f830' and 'signed_layout' in self.labels and 'links' not in self.labels:s='3dffff0000'
        super().h(s)
    def l(self,n):
        super().l(n)
        h,j=self.h,self.r
        def mark(name):Bytes.l(self,name)
        if n in ('next','enter'):
            h('83bd0c02000030');j('0f87','pagedown')
        if n!='publish':return
        h('83bd7c02000000');j('0f84','short_view')
        h('83bdd003000000');j('0f84','page_range')
        h('83bd0c05000000');j('0f85','page_range')
        h('c7850c0500000a000000')
        mark('page_range')
        h('48b8'+q(CTX)+'8b90b0010000 81fa00020000');j('0f86','short_view')
        h('81fa'+d(LIMIT));j('0f87','fatal')
        h('486bbd180500001e 4189f8 448d8f4a010000 488db0'+d(CACHE)+'488db8'+d(previous.LIST)+'4531d2')
        mark('clip_cmd')
        h('8b4608 4439c8');j('0f83','invisible')
        h('034610 4439c0');j('0f86','invisible')
        h('6a1059 f348a5 41ffc2 4181fa00020000');j('0f84','report_view')
        j('e9','clip_next')
        mark('invisible');h('4881c680000000')
        mark('clip_next');h('ffca');j('0f85','clip_cmd')
        mark('report_view');h('4489953c050000')
        mark('short_view')
