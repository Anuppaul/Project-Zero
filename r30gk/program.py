"""Byte packing and catalog references shared by the native consumers."""
from byte_layout import Image,imm
class Program(Image):
    def __init__(self,ids):
        super().__init__();self.ids=ids;self.rs=[]
    def ext(self,i,op='e8'):
        self.h(op);self.rs.append((0,len(self.b),self.ids.index(i)+1,0,1,0));self.h('00000000')
    def result(self):return self.finish(),self.rs,self.ids
    def exits(self):
        self.h('31ff');self.rel('e9','exit')
        self.label('fail');self.h('bf01000000')
        self.label('exit');self.h('b83c000000 0f05 0f0b')
    def guard(self):
        self.h('4885c0');self.rel('0f88','fail')
def refuse(a):
    a.label('bad');a.h('48c7c0eaffffff c3')
