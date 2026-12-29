"""External independent HarfBuzz oracle for primary-first two-font policy."""
import sys,json,ctypes as C
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
sys.path.insert(0,str(R/'r30cc'))
from hb_oracle import Oracle
from font_data import FONT
from font_asset import LATIN
class Feature(C.Structure):
    _fields_=[("tag",C.c_uint32),("value",C.c_uint32),("start",C.c_uint32),("end",C.c_uint32)]
class Mixed:
    def __init__(self):
        self.info=json.loads((H/'font.json').read_text())
        self.cp={int(k) for k in self.info['glyph_map']}
        self.alias=self.info['canonical_pairs']
        self.namespace={int(v):int(k) for k,v in self.info['original_font_gid'].items()}
        self.b=Oracle(FONT);self.l=Oracle(LATIN)
        self.l.script=self.l.f('hb_script_from_string',C.c_uint32,[C.c_char_p,C.c_int])(b'Latn',4)
        self.l.lang=self.l.f('hb_language_from_string',C.c_void_p,[C.c_char_p,C.c_int])(b'en',2)
        self.features=(Feature*2)(Feature(int.from_bytes(b'liga','big'),0,0,0xffffffff),Feature(int.from_bytes(b'clig','big'),0,0,0xffffffff))
    def segments(self,s):
        groups=[];i=0
        while i<len(s):
            if s[i:i+2] in self.alias:part=s[i:i+2];fallback=True
            else:part=s[i];fallback=ord(part) in self.cp
            if groups and groups[-1][0]==fallback:groups[-1]=(fallback,groups[-1][1]+part)
            else:groups.append((fallback,part))
            i+=len(part)
        return groups
    def records(self,s):
        out=[];base=0
        for fallback,t in self.segments(s):
            o=self.l if fallback else self.b;raw=t.encode()
            if fallback:
                o.reset(o.buf);o.add(o.buf,raw,len(raw),0,len(raw));o.setdir(o.buf,4);o.setscript(o.buf,o.script);o.setlang(o.buf,o.lang);o.shape(o.font,o.buf,self.features,len(self.features))
                n=C.c_uint32();inf=o.info(o.buf,C.byref(n));p=o.pos(o.buf,C.byref(n));gs=[(self.namespace[inf[j].codepoint],p[j].x_advance,p[j].x_offset,p[j].y_offset) for j in range(n.value)]
            else:gs=o.run(t)
            n=C.c_uint32();inf=o.info(o.buf,C.byref(n));clusters=[inf[j].cluster for j in range(n.value)]
            ends=dict(zip(sorted(set(clusters)),sorted(set(clusters))[1:]+[len(raw)]))
            out.extend((*q,base+c,base+ends[c]) for q,c in zip(gs,clusters));base+=len(raw)
        return out
    def close(self):self.b.close();self.l.close()
