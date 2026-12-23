"""Reference trusted Linux loader: resolve only the kernel vDSO clock, bind RW then seal RX."""
import ctypes as C,mmap,pathlib,struct
ROOT=pathlib.Path(__file__).resolve().parent
def kernel_clock():
 lib=C.CDLL('linux-vdso.so.1')
 ptr=C.cast(lib.__vdso_clock_gettime,C.c_void_p).value
 # Reject symbols outside the process's actual kernel vDSO executable mapping.
 for line in pathlib.Path('/proc/self/maps').read_text().splitlines():
  if line.endswith('[vdso]'):
   span,perms,*_=line.split();lo,hi=(int(x,16) for x in span.split('-'))
   if 'x' in perms and lo<=ptr<hi:return ptr
 raise RuntimeError('kernel vDSO clock not resolved in executable mapping')
class Candidate:
 def __init__(self,bound=True,*,test_clock=None):
  raw=(ROOT/'network.bin').read_bytes()
  offsets={k:int(v,16) for v,k in (x.split() for x in (ROOT/'network.map').read_text().splitlines())}
  self.mm=mmap.mmap(-1,len(raw),prot=3);self.mm.write(raw)
  slot=offsets['clock.slot']
  if slot<0 or slot%8 or raw[slot:slot+8]!=b'\0'*8:raise ValueError('invalid clock slot')
  if test_clock is not None:
   self.test_clock=test_clock;ptr=C.cast(test_clock,C.c_void_p).value
  elif bound:ptr=kernel_clock()
  else:ptr=0
  struct.pack_into('<Q',self.mm,slot,ptr)
  base=C.addressof(C.c_char.from_buffer(self.mm));lib=C.CDLL(None)
  lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];lib.mprotect.restype=C.c_int
  if lib.mprotect(base,len(raw),5)!=0:raise OSError('cannot seal native component RX')
  sigs=[(C.c_void_p,C.c_uint,C.c_uint,C.c_int,C.c_int),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,C.c_void_p,C.c_size_t),(C.c_void_p,)]
  self.init,self.recv,self.send,self.eof=[C.CFUNCTYPE(C.c_int,*sig)(base+offsets['sdk.'+name]) for name,sig in zip(('init','recv','send','eof'),sigs)]
