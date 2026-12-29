"""External HarfBuzz font-unit oracle; not a runtime dependency."""
import ctypes as C
P=C.c_void_p;U=C.c_uint32;I=C.c_int32
class Info(C.Structure):_fields_=[("codepoint",U),("mask",U),("cluster",U),("var1",U),("var2",U)]
class Pos(C.Structure):_fields_=[("x_advance",I),("y_advance",I),("x_offset",I),("y_offset",I),("var",U)]
class Oracle:
    def __init__(self,path):
        self.h=C.CDLL("libharfbuzz.so.0")
        def f(name,ret,args):
            x=getattr(self.h,name);x.restype=ret;x.argtypes=args;return x
        self.f=f
        self.blob=f("hb_blob_create_from_file_or_fail",P,[C.c_char_p])(str(path).encode());assert self.blob
        self.face=f("hb_face_create",P,[P,U])(self.blob,0);self.font=f("hb_font_create",P,[P])(self.face)
        f("hb_ot_font_set_funcs",None,[P])(self.font);f("hb_font_set_scale",None,[P,I,I])(self.font,1000,1000)
        self.version=f("hb_version_string",C.c_char_p,[])().decode()
        self.buf=f("hb_buffer_create",P,[])()
        self.destroy=f("hb_buffer_destroy",None,[P])
        self.add=f("hb_buffer_add_utf8",None,[P,C.c_char_p,I,U,I])
        self.guess=f("hb_buffer_guess_segment_properties",None,[P])
        self.setdir=f("hb_buffer_set_direction",None,[P,U]);self.setscript=f("hb_buffer_set_script",None,[P,U])
        self.script=f("hb_script_from_string",U,[C.c_char_p,I])(b"Beng",4)
        self.setlang=f("hb_buffer_set_language",None,[P,P]);self.lang=f("hb_language_from_string",P,[C.c_char_p,I])(b"bn",2)
        self.shape=f("hb_shape",None,[P,P,P,U])
        self.info=f("hb_buffer_get_glyph_infos",C.POINTER(Info),[P,C.POINTER(U)])
        self.pos=f("hb_buffer_get_glyph_positions",C.POINTER(Pos),[P,C.POINTER(U)])
        self.reset=f("hb_buffer_reset",None,[P])
    def run(self,s):
        b=s.encode();self.reset(self.buf);self.add(self.buf,b,len(b),0,len(b));self.setdir(self.buf,4);self.setscript(self.buf,self.script);self.setlang(self.buf,self.lang);self.shape(self.font,self.buf,None,0)
        n=U();i=self.info(self.buf,C.byref(n));p=self.pos(self.buf,C.byref(n))
        return [(i[j].codepoint,p[j].x_advance,p[j].x_offset,p[j].y_offset) for j in range(n.value)]
    def close(self):
        self.destroy(self.buf)
        for n,o in (("hb_font_destroy",self.font),("hb_face_destroy",self.face),("hb_blob_destroy",self.blob)):self.f(n,None,[P])(o)
