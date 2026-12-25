"""External packing and relative fixups only; no assembler or instruction selection."""
import struct
from pathlib import Path
def imm(n):return struct.pack('<I',n&0xffffffff).hex()
class Image:
 def __init__(self):self.b=bytearray();self.labels={};self.fixes=[]
 def h(self,s):self.b.extend(bytes.fromhex(s))
 def label(self,s):assert s not in self.labels;s=str(s);self.labels[s]=len(self.b)
 def rel(self,op,s):self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
 def finish(self):
  for p,s in self.fixes:struct.pack_into('<i',self.b,p,self.labels[s]-p-4)
  return bytes(self.b)
def elf(code):
 size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
def emit(path,data):
 path=Path(path);path.write_bytes(data);path.chmod(0o755)
