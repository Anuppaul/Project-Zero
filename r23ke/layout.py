"""Direct literal x86-64 instruction bytes; layout, constants and rel32 only."""
import hashlib,pathlib,struct,sys
R=pathlib.Path(__file__).resolve().parent
def imm(n):return struct.pack('<I',n).hex()
class Image:
 def __init__(self):self.b=bytearray();self.labels={};self.fixes=[]
 def h(self,s):self.b.extend(bytes.fromhex(s))
 def label(self,s):assert s not in self.labels;self.labels[s]=len(self.b)
 def rel(self,op,s):self.h(op);self.fixes.append((len(self.b),s));self.h('00000000')
 def finish(self):
  for p,s in self.fixes:struct.pack_into('<i',self.b,p,self.labels[s]-p-4)
  return bytes(self.b)
def layout():
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);bad=lambda op='0f85':j(op,'bad');call=lambda s:j('e8',s);go=lambda s:j('e9',s)
 INLEN,FINAL,HLIT,HDIST,HCLEN,IDX,TOTAL,VAL,LEN,DIST,TMP=range(0,88,8)
 LENS=0x100;CLENS=0x280;CT=0x300;LT=0x800;DT=0xd00
 CAP=0x400000
 def save(off):h('49898424'+imm(off))
 def get(off):h('498b8424'+imm(off))
 def seti(off,n):h('49c78424'+imm(off)+imm(n))
 def rsi(off):h('498db424'+imm(off))
 def rdi(off):h('498dbc24'+imm(off))
 def bits(n):h('b9'+imm(n));call('bits')
 def syscall(n):h('b8'+imm(n)+' 0f05')
 def build(lens,count,tree,kind):
  rsi(lens);h('b9'+imm(count));rdi(tree);h('ba'+imm(kind));call('build')
 # r12 context; rbx input; rbp output; r13 bit cursor; r14 bit limit; r15 output count.
 h('31ff be00508000 ba03000000 41ba22000000 41b8ffffffff 4531c9');syscall(9);h('4885c0');bad('0f88')
 h('4989c4')
 # Guard pages separate input/output and follow output; no executable mapping.
 for off in (0x403000,0x804000):
  rdi(off);h('be00100000 31d2');syscall(10);h('4885c0');bad()
 h('498d9c24'+imm(0x2000)+' 498dac24'+imm(0x404000)+' 4531ff fc')
 # stdin bounded read, including one extra byte to detect overflow.
 L('input');h('31c0 31ff 4a8d343b ba'+imm(CAP+1)+' 4c29fa 0f05 4883f8fc');z('input')
 h('4885c0');bad('0f88');z('input.done');h('4901c7 4981ff'+imm(CAP));bad('0f87');go('input')
 L('input.done');h('4983ff12');bad('0f82');h('813b1f8b0800');bad()
 h('4c89f8');save(INLEN);h('4d89fe 4983ee08 49c1e603 41bd50000000 4531ff')
 L('block');bits(3);h('89c2 83e201 41899424'+imm(FINAL)+' d1e8 83f800');z('stored');h('83f801');z('fixed');h('83f802');z('dynamic');go('bad')
 # Stored blocks, verify complemented length and both spans before copy.
 L('stored');h('4983c507 4983e5f8');bits(16);save(LEN);bits(16);h('89c2');get(LEN);h('35ffff0000 39d0');bad()
 get(LEN);h('4889c1 48c1e003 4c01e8 4c39f0');bad('0f87');h('4989c5')
 h('4a8d0439 483d'+imm(CAP));bad('0f87')
 h('4c89ee 48c1ee03 4801de 4829ce 4a8d7c3d00 4901cf fc f3a4');go('block.end')
 # Fixed code lengths, canonical build.
 L('fixed');rdi(LENS)
 for n,v in ((144,8),(112,9),(24,7),(8,8),(32,5)):
  h('b9'+imm(n)+' b0'+f'{v:02x}'+' f3aa')
 build(LENS,288,LT,1);build(LENS+288,32,DT,2);go('compressed')
 # Dynamic trees: bounded HLIT/HDIST/HCLEN; repeat expansion exact.
 L('dynamic');bits(5);h('05'+imm(257)+' 3d'+imm(286));bad('0f87');save(HLIT)
 bits(5);h('ffc0 83f81e');bad('0f87');save(HDIST);bits(4);h('83c004');save(HCLEN)
 rdi(CLENS);h('31c0 b913000000 f3aa');seti(IDX,0)
 L('cl.loop');get(IDX);h('493b8424'+imm(HCLEN));z('cl.done')
 bits(3);h('89c6');get(IDX);j('488d3d','order');h('0fb61407');rdi(CLENS);h('89f0 880417')
 h('49ff8424'+imm(IDX));go('cl.loop')
 L('cl.done');build(CLENS,19,CT,0);get(HLIT);h('49038424'+imm(HDIST));save(TOTAL);seti(IDX,0)
 L('lens.loop');get(IDX);h('493b8424'+imm(TOTAL));z('lens.done')
 rdi(CT);call('decode');h('83f80f');j('0f86','lens.direct');h('83f810');z('lens.prev');h('83f811');z('lens.zero3');h('83f812');nz('bad')
 seti(VAL,0);bits(7);h('83c00b');go('lens.repeat')
 L('lens.zero3');seti(VAL,0);bits(3);h('83c003');go('lens.repeat')
 L('lens.prev');get(IDX);h('4885c0');bad('0f84');rdi(LENS);h('0fb64407ff');save(VAL);bits(2);h('83c003');go('lens.repeat')
 L('lens.direct');save(VAL);h('b801000000')
 L('lens.repeat');h('498b9424'+imm(IDX)+' 488d0c02 493b8c24'+imm(TOTAL));bad('0f87')
 h('49898c24'+imm(IDX)+' 89c1');rdi(LENS);h('4801d7');get(VAL);h('f3aa');go('lens.loop')
 L('lens.done');h('4180bc24'+imm(LENS+256)+'00');bad('0f84')
 rsi(LENS);h('418b8c24'+imm(HLIT));rdi(LT);h('ba01000000');call('build')
 rsi(LENS);get(HLIT);h('4801c6 418b8c24'+imm(HDIST));rdi(DT);h('ba02000000');call('build')
 # Decode literal/EOB or length/distance pair; overlap copy is forward REP MOVSB.
 L('compressed');rdi(LT);call('decode');h('3d00010000');j('0f82','literal');z('block.end')
 h('2d01010000 83f81c');bad('0f87');save(TMP)
 j('488d3d','lenbase');h('8b0487');save(LEN);get(TMP);j('488d3d','lenextra');h('0fb60c07');call('bits');h('49018424'+imm(LEN))
 rdi(DT);call('decode');h('83f81d');bad('0f87');save(TMP)
 j('488d3d','distbase');h('8b0487');save(DIST);get(TMP);j('488d3d','distextra');h('0fb60c07');call('bits');h('49018424'+imm(DIST))
 get(DIST);h('4c39f8');bad('0f87');h('4889c2');get(LEN);h('4a8d0c38 4881f9'+imm(CAP));bad('0f87')
 h('4a8d7c3d00 4889fe 4829d6 4889c1 4901c7 fc f3a4');go('compressed')
 L('literal');h('4981ff'+imm(CAP));bad('0f83');h('4288443d00 49ffc7');go('compressed')
 L('block.end');h('4183bc24'+imm(FINAL)+'00');z('block')
 # Require exact final byte boundary (unused final padding bits permitted), ISIZE and CRC32.
 h('4983c507 4983e5f8 4d39f5');bad();get(INLEN);h('488d5403f8 44397a04');bad()
 h('b8ffffffff 31c9');j('4c8d05','crc.table')
 L('crc');h('4c39f9');z('crc.done');h('32440d00 0fb6d0 c1e808 41330490 48ffc1');go('crc')
 L('crc.done');h('f7d0 89c1');get(INLEN)
 # CRC compare and output only after validation.
 h('488d5403f8 390a');bad()
 h('4531ed')
 L('write');h('4d39fd');z('ok');h('b801000000 bf01000000 4a8d742d00 4c89fa 4c29ea 0f05 4883f8fc');z('write')
 h('4885c0');bad('0f8e');h('4901c5');go('write')
 L('ok');h('31ff');go('exit')
 L('bad');h('bf01000000')
 L('exit');syscall(60);h('0f0b')
 # bits(ecx=n,0..16) -> eax. Preserves r8..r11 and callee-saved except r13.
 L('bits');h('498d440d00')
 h('4c39f0');bad('0f87')
 h('4c89ea 48c1ea03 8b0413 89ce 4489ea 83e207 89d1 d3e8 89f1 ba01000000 d3e2 ffca 21d0 4901cd c3')
 # build(rsi=lens, ecx=count,rdi=tree,edx=kind) -> counts[16] and symbols[288].
 # Kind 0 complete CL tree; kind1 lit; kind2 distance (empty or singleton allowed).
 L('build');h('4189ca 4189d3 57 31c0 b910000000 f3ab 5f 4531c0')
 L('build.count');h('4539d0');z('build.check');h('420fb60406 83f80f');bad('0f87');h('85c0');z('build.next');h('ff0487')
 L('build.next');h('41ffc0');go('build.count')
 L('build.check');h('b801000000 b901000000')
 L('build.left');h('01c0 2b048f');bad('0f88');h('ffc1 83f910');j('0f82','build.left')
 h('85c0');z('build.sort');h('4585db');bad('0f84')
 h('3d00800000');nz('build.singleton');h('4183fb02');nz('bad');go('build.sort')
 L('build.singleton');h('3d00400000');bad();h('837f0401');bad()
 L('build.sort');h('4531c0 b901000000')
 L('build.len');h('4531c9')
 L('build.scan');h('4539d1');z('build.len.next');h('42380c0e');nz('build.scan.next');h('46894c8740 41ffc0')
 L('build.scan.next');h('41ffc1');go('build.scan')
 L('build.len.next');h('ffc1 83f910');j('0f82','build.len');h('c3')
 # decode(rdi=tree): canonical bit-by-bit code, first, index, length.
 L('decode');h('57 4531c0 4531c9 4531d2 41bb01000000')
 L('decode.loop');bits(1);h('4501c0 4109c0 488b3c24 428b149f 4489c0 4429c8 39d0');j('0f82','decode.found')
 h('4101d2 4101d1 4501c9 41ffc3 4183fb0f');j('0f86','decode.loop');go('bad')
 L('decode.found');h('4401d0 8b448740 4883c408 c3')
 # Constant data.
 L('order');a.b.extend(bytes([16,17,18,0,8,7,9,6,10,5,11,4,12,3,13,2,14,1,15]))
 L('lenbase');a.b.extend(struct.pack('<29I',3,4,5,6,7,8,9,10,11,13,15,17,19,23,27,31,35,43,51,59,67,83,99,115,131,163,195,227,258))
 L('lenextra');a.b.extend(bytes([0]*8+[1]*4+[2]*4+[3]*4+[4]*4+[5]*4+[0]))
 L('distbase');a.b.extend(struct.pack('<30I',1,2,3,4,5,7,9,13,17,25,33,49,65,97,129,193,257,385,513,769,1025,1537,2049,3073,4097,6145,8193,12289,16385,24577))
 L('distextra');a.b.extend(bytes([0]*4+[n for n in range(1,14) for _ in range(2)]))
 L('crc.table')
 for i in range(256):
  v=i
  for _ in range(8):v=(v>>1)^(0xedb88320 if v&1 else 0)
  a.b.extend(struct.pack('<I',v))
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'gunzip-native';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
