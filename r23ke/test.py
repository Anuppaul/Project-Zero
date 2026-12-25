"""External gzip/DEFLATE fixture writer and independent bounded zlib oracle."""
import binascii,csv,gzip,hashlib,os,pathlib,random,struct,subprocess as sp,sys,zlib
R=pathlib.Path(__file__).resolve().parent
F=R.parent/'r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz'
CAP=4*1024*1024
HEADER=bytes.fromhex('1f8b08000000000002ff')
def member(body,raw):return HEADER+body+struct.pack('<II',binascii.crc32(raw)&0xffffffff,len(raw)&0xffffffff)
def compress(raw,level=6,strategy=zlib.Z_DEFAULT_STRATEGY):
 c=zlib.compressobj(level,zlib.DEFLATED,-15,8,strategy)
 return member(c.compress(raw)+c.flush(),raw)
def oracle(data):
 if not 18<=len(data)<=CAP or data[:4]!=HEADER[:4]:return None
 try:
  z=zlib.decompressobj(-15);out=z.decompress(data[10:-8],CAP+1)
  if len(out)>CAP or not z.eof or z.unused_data or z.unconsumed_tail:return None
  if data[-8:]!=struct.pack('<II',binascii.crc32(out)&0xffffffff,len(out)):return None
  return out
 except zlib.error:return None
class Bits:
 def __init__(self):self.v=[]
 def emit(self,v,n):
  for i in range(n):self.v.append((v>>i)&1)
 def code(self,v,n):
  for i in range(n-1,-1,-1):self.v.append((v>>i)&1)
 def bytes(self):
  a=bytearray((len(self.v)+7)//8)
  for i,v in enumerate(self.v):a[i//8]|=v<<(i%8)
  return bytes(a)
 def fixed(self,s):
  if 0<=s<=143:self.code(s+0x30,8)
  elif s<=255:self.code(s-144+0x190,9)
  elif s<=279:self.code(s-256,7)
  else:self.code(s-280+0xc0,8)
def fixed_bad(symbols,distance=None):
 b=Bits();b.emit(3,3)
 for s in symbols:b.fixed(s)
 if distance is not None:b.code(distance,5)
 b.fixed(256);return member(b.bytes(),b'')
def dynamic_bad(cl):
 b=Bits();b.emit(5,3);b.emit(0,5);b.emit(0,5);b.emit(0,4)
 for x in cl:b.emit(x,3)
 return member(b.bytes(),b'')
def hand_dynamic(kind):
 # CL alphabet 0,1,16,18 all two-bit canonical, others absent.
 # Code length order includes 1 at index17 -> HCLEN=18.
 b=Bits();b.emit(5,3);b.emit(0,5);b.emit(30 if kind=='reserved-dist-count-31' else 31 if kind=='reserved-dist-count-32' else 0,5);b.emit(14,4)
 order=[16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1]
 for sym in order:b.emit(2 if sym in (0,1,16,18) else 0,3)
 def cl(sym):b.code({0:0,1:1,16:2,18:3}[sym],2)
 if kind=='repeat-first':cl(16);b.emit(0,2)
 elif kind=='repeat-overrun':
  cl(18);b.emit(127,7);cl(18);b.emit(127,7)
 elif kind.startswith('reserved-dist-count'):
  cl(18);b.emit(127,7);cl(18);b.emit(107,7);cl(1);cl(18);b.emit((31 if kind.endswith('31') else 32)-11,7);b.code(0,1)
 elif kind in ('empty-dist','singleton-dist','no-eob'):
  # 256 zeros then EOB length 1; distance length one or zero.
  cl(18);b.emit(127,7);cl(18);b.emit(107,7);cl(1 if kind!='no-eob' else 0);cl(1 if kind=='singleton-dist' else 0)
  b.code(0,1)
 return member(b.bytes(),b'')
def main(out):
 rows=[]
 def case(label,data,expected=None,valid=False):
  # Oracle determines validity for fuzzed cases; explicit valid/invalid fixtures checked too.
  want=oracle(data)
  if valid:assert want==expected,(label,'oracle mismatch')
  elif expected is not None:assert want==expected,label
  p=sp.run([R/'gunzip-native'],input=data,capture_output=True,timeout=5)
  assert (p.returncode,p.stdout,p.stderr)==(0,want,b'') if want is not None else (p.returncode,p.stdout,p.stderr)==(1,b'',b''),(label,p.returncode,len(p.stdout),None if want is None else len(want),p.stderr)
  rows.append((label,len(data),len(want) if want is not None else -1,'accept' if want is not None else 'reject'))
 def invalid(label,data):
  assert oracle(data) is None,label;case(label,data)
 frozen=F.read_bytes()
 assert len(frozen)==41012 and hashlib.sha256(frozen).hexdigest()=='d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f'
 raw=gzip.decompress(frozen);assert len(raw)==194560
 case('frozen authenticated archive',frozen,raw,True)
 rng=random.Random(2305)
 for n in (0,1,2,3,7,15,31,255,256,257,258,259,511,512,1024,4096,32767,32768,32769,65535,65536,131072):
  for pattern in ('random','repeat','sequence'):
   x=(rng.randbytes(n) if pattern=='random' else (b'abcde'*((n+4)//5))[:n] if pattern=='repeat' else (bytes(range(256))*((n+255)//256))[:n])
   for level,strategy in ((0,zlib.Z_DEFAULT_STRATEGY),(1,zlib.Z_FIXED),(6,zlib.Z_DEFAULT_STRATEGY),(9,zlib.Z_HUFFMAN_ONLY),(5,zlib.Z_RLE)):
    case(f'valid {n} {pattern} {level}/{strategy}',compress(x,level,strategy),x,True)
 # Random valid combinations and sync/full flush multiblock streams.
 for i in range(120):
  chunks=[rng.randbytes(rng.randrange(0,2048)) if j%2 else bytes([rng.randrange(256)])*rng.randrange(0,8192) for j in range(1+rng.randrange(5))]
  c=zlib.compressobj(rng.randrange(1,10),zlib.DEFLATED,-15)
  body=b''.join(c.compress(x)+c.flush(zlib.Z_SYNC_FLUSH if j%2 else zlib.Z_FULL_FLUSH) for j,x in enumerate(chunks))+c.flush()
  x=b''.join(chunks);case(f'multiblock {i}',member(body,x),x,True)
 for kind in ('empty-dist','singleton-dist'):case('handcrafted '+kind,hand_dynamic(kind),b'',True)
 for kind in ('repeat-first','repeat-overrun','no-eob','reserved-dist-count-31','reserved-dist-count-32'):invalid('malformed '+kind,hand_dynamic(kind))
 for n in (CAP-1,CAP):
  x=b'A'*n;case('expanded boundary '+str(n),compress(x),x,True)
 invalid('expanded cap plus one',compress(b'A'*(CAP+1)))
 # Stored random streams just below and above compressed cap, exact bound with handcrafted empty stored blocks.
 body=compress(rng.randbytes(CAP),0);invalid('compressed cap overflow',body)
 x=b'X'*(CAP-18-5*64)
 def stored(x):
  b=bytearray()
  chunks=[x[i:i+65535] for i in range(0,len(x),65535)] or [b'']
  for i,c in enumerate(chunks):b.extend(bytes([i==len(chunks)-1])+struct.pack('<HH',len(c),65535-len(c))+c)
  return member(b,x)
 d=stored(x)
 assert len(d)==CAP,(len(d),len(x));case('exact compressed cap',d,x,True);invalid('compressed cap plus one exact',d+b'x')
 # Explicit metadata/trailer/structural rejection.
 for i in range(4):
  x=bytearray(frozen);x[i]^=1;invalid('header field '+str(i),bytes(x))
 for flg in (1,2,4,8,16,32,64,128,255):
  x=bytearray(frozen);x[3]=flg;invalid('unsupported gzip flag '+str(flg),bytes(x))
 for i in range(8):
  x=bytearray(frozen);x[-1-i]^=1;invalid('trailer mutation '+str(i),bytes(x))
 invalid('concatenated members',frozen+compress(b'x'));invalid('trailing bytes',frozen+b'x');invalid('reserved block type',member(b'\x07',b''))
 invalid('stored LEN NLEN',member(b'\x01\x01\x00\x00\x00x',b'x'))
 invalid('fixed reserved literal 286',fixed_bad([286]));invalid('fixed reserved literal 287',fixed_bad([287]));invalid('distance before output',fixed_bad([257],0));invalid('reserved distance 30',fixed_bad([65,257],30));invalid('reserved distance 31',fixed_bad([65,257],31))
 for cl in ([1,1,1,1],[0,0,0,1],[0,0,0,0]):invalid('invalid code-length tree '+str(cl),dynamic_bad(cl))
 for i in list(range(40))+list(range(len(frozen)-40,len(frozen))):invalid('frozen truncation '+str(i),frozen[:i])
 for i in range(150):
  n=rng.randrange(len(frozen));invalid('random truncation '+str(i),frozen[:n])
 # Single-bit mutations including metadata, padding and compressed payload; oracle can accept
 # mutations that do not alter decoded bytes (e.g. gzip metadata or ignored padding).
 for i in range(1600):
  n=rng.randrange(len(frozen));x=bytearray(frozen);x[n]^=1<<rng.randrange(8);case('frozen bit mutation '+str(i),bytes(x))
 for i in range(400):
  x=bytearray(frozen)
  for _ in range(1+rng.randrange(6)):x[rng.randrange(len(x))]=rng.randrange(256)
  case('frozen multibyte mutation '+str(i),bytes(x))
 for i in range(180):case('random bytes '+str(i),rng.randbytes(rng.randrange(0,2048)))
 with open(out,'w',newline='') as f:
  w=csv.writer(f);w.writerow(('case','compressed_bytes','oracle_expanded_bytes','result'));w.writerows(rows)
 print(len(rows),'differential cases passed',sum(x[-1]=='accept' for x in rows),'accepted',sum(x[-1]=='reject' for x in rows),'rejected')
if __name__=='__main__':main(sys.argv[1])
