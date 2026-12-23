"""Independent resolver checks, guarded ELF mutation, aux stack checks, live RX evidence."""
import ctypes as C,mmap,pathlib,struct,os,random,socket,subprocess as sp,time
R=pathlib.Path(__file__).resolve().parent
lib=C.CDLL(None);lib.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];lib.mprotect.restype=C.c_int
def seal(mm,n):
 p=C.addressof(C.c_char.from_buffer(mm));assert lib.mprotect(p,n,5)==0;return p
code=(R/'resolver.bin').read_bytes();mm=mmap.mmap(-1,len(code),prot=3);mm.write(code);base=seal(mm,len(code))
offsets={k:int(v,16) for v,k in (l.split() for l in (R/'resolver.map').read_text().splitlines())}
resolve=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_size_t)(base+offsets['resolve']);aux=C.CFUNCTYPE(C.c_void_p,C.c_void_p)(base+offsets['aux'])
def vdso(maps):
 for line in maps.splitlines():
  if line.endswith('[vdso]'):
   lo,hi=map(lambda v:int(v,16),line.split()[0].split('-'));assert 'x' in line.split()[1];return lo,hi
 raise AssertionError('no executable vDSO')
lo,hi=vdso(pathlib.Path('/proc/self/maps').read_text());data=C.string_at(lo,hi-lo)
dl=C.CDLL('libc.so.6');dl.dlvsym.argtypes=[C.c_void_p,C.c_char_p,C.c_char_p];dl.dlvsym.restype=C.c_void_p
kernel=C.CDLL('linux-vdso.so.1')
want=dl.dlvsym(kernel._handle,b'__vdso_clock_gettime',b'LINUX_2.6')
assert want and lo<=want<hi and resolve(lo,hi-lo)==want
delta=want-lo
print('kernel symbol resolved exactly against independent versioned dlvsym oracle')
# AUX stack synthetic cases use real kernel base, never arbitrary nonzero addresses.
def checkaux(values,expected):
 arr=(C.c_uint64*len(values))(*values);assert aux(C.addressof(arr))==expected
checkaux([1,1,0,0,6,4096,33,lo,0,0],want)
for values in ([1,1,0,0,6,4096,0,0],[1,1,0,0,33,lo,0,0],[1,1,0,0,6,8192,33,lo,0,0],[1,1,0,0,6,4096,33,lo,33,lo,0,0],[1,1,0,0,6,4096,6,4096,33,lo,0,0],[1,1,1,0,6,4096,33,lo,0,0],[1025],[1,1,0,0,6,4096,33,lo+1,0,0]):
 checkaux(values,None)
assert aux(None)==None
print('1 positive and 9 negative auxv cases')
# Guarded copy, caller-provided mapped length; never execute symbols from mutated images.
page=mmap.PAGESIZE;size=len(data);assert size%page==0
guard=mmap.mmap(-1,size+page*2,prot=3);g=C.addressof(C.c_char.from_buffer(guard));assert lib.mprotect(g,page,0)==lib.mprotect(g+page+size,page,0)==0
buf=g+page
def probe(d,limit=None):
 C.memmove(buf,d,len(d));return resolve(buf,len(d) if limit is None else limit)
assert probe(data)==buf+delta
phoff=struct.unpack_from('<Q',data,32)[0];phnum=struct.unpack_from('<H',data,56)[0]
ph={struct.unpack_from('<I',data,phoff+56*i)[0]:phoff+56*i for i in range(phnum)}
load=ph[1];dyn=ph[2];extent=struct.unpack_from('<Q',data,load+32)[0]
doff,dsize=struct.unpack_from('<Q',data,dyn+16)[0],struct.unpack_from('<Q',data,dyn+32)[0]
tags={struct.unpack_from('<Q',data,j)[0]:j for j in range(doff,doff+dsize,16) if struct.unpack_from('<Q',data,j)[0]}
def val(t):return struct.unpack_from('<Q',data,tags[t]+8)[0]
hashoff=val(4);symoff=val(6);stroff=val(5);strsz=val(10);versym=val(0x6ffffff0);verdef=val(0x6ffffffc)
nchain=struct.unpack_from('<I',data,hashoff+4)[0]
idx=next(i for i in range(nchain) if data[stroff+struct.unpack_from('<I',data,symoff+24*i)[0]:].startswith(b'__vdso_clock_gettime\0'))
sym=symoff+24*idx;name=stroff+struct.unpack_from('<I',data,sym)[0]
mutations=[(0,'I',0),(4,'B',1),(5,'B',2),(6,'B',0),(16,'H',2),(18,'H',3),(20,'I',2),(32,'Q',0),(32,'Q',2**64-1),(52,'H',63),(54,'H',55),(56,'H',0),(56,'H',33),(load+4,'I',7),(load+8,'Q',1),(load+16,'Q',1),(load+32,'Q',extent+1),(load+40,'Q',0),(dyn+16,'Q',2**64-1),(dyn+32,'Q',2**64-1),(dyn+40,'Q',0),(hashoff,'I',0),(hashoff+4,'I',0),(hashoff+4,'I',4097),(hashoff,'I',2**32-1),(sym,'I',strsz),(sym+4,'B',0x11),(sym+5,'B',1),(sym+6,'H',0),(sym+6,'H',0xfff1),(sym+8,'Q',0),(sym+8,'Q',extent),(sym+16,'Q',0),(sym+16,'Q',2**64-1),(name,'B',ord('X')),(name+20,'B',ord('X')),(versym+idx*2,'H',0),(versym+idx*2,'H',0x8002),(verdef,'H',0),(verdef+16,'I',0)]
# Locate version definition for the target, then corrupt its name/index/aux.
vindex=struct.unpack_from('<H',data,versym+idx*2)[0];v=verdef
for _ in range(val(0x6ffffffd)):
 if struct.unpack_from('<H',data,v+4)[0]==vindex:break
 v+=struct.unpack_from('<I',data,v+16)[0]
else:raise AssertionError('missing real version definition')
vaux=v+struct.unpack_from('<I',data,v+12)[0]
vname=stroff+struct.unpack_from('<I',data,vaux)[0]
mutations += [(v+4,'H',0),(v+6,'H',0),(v+12,'I',2**32-1),(vaux,'I',strsz),(vname,'B',ord('X')),(tags[0x6ffffef5],'Q',4)]
for t in (4,5,6,10,11,0x6ffffff0,0x6ffffffc,0x6ffffffd):
 mutations.extend([(tags[t]+8,'Q',0),(tags[t]+8,'Q',2**64-1)])
for off,fmt,value in mutations:
 d=bytearray(data);struct.pack_into('<'+fmt,d,off,value);assert probe(bytes(d))==None,(off,fmt,value)
for n in (0,1,63,64,phoff+phnum*56-1,extent-1,65537):
 assert probe(data,n)==None,n
assert resolve(None,hi-lo)==None
for n in (1,63,64,phoff+phnum*56-1,extent-1):
 edge=buf+size-n;C.memmove(edge,data,n);assert resolve(edge,n)==None
print(len(mutations)+13,'explicit malformed/truncated resolver cases rejected (5 at inaccessible page edge)')
rng=random.Random(22042)
for _ in range(1000):
 d=bytearray(data)
 for __ in range(rng.randint(1,5)):
  at=rng.randrange(extent);d[at]^=rng.randint(1,255)
 got=probe(bytes(d))
 assert got is None or buf<=got<buf+extent
print('1000 bounded mutated-image trials completed (nonzero results not executed)')
# native live map evidence; compare raw SDK copy except slot, confirm pointer in child vDSO and correct offset.
sdk=(R.parent/'r22d1'/'network.bin').read_bytes()
slot=int(next(x.split()[0] for x in (R.parent/'r22d1'/'network.map').read_text().splitlines() if x.endswith('clock.slot')),16)
for mode in ('b','f',''):
 a,b=socket.socketpair()
 with a,b:
  p=sp.Popen([R/'reader',str(a.fileno())]+([mode] if mode else []),pass_fds=[a.fileno()]);a.close()
  try:
   for _ in range(100):
    maps=pathlib.Path(f'/proc/{p.pid}/maps').read_text()
    lines=[l for l in maps.splitlines() if len(l.split())==5 and l.split()[1]=='r-xp' and int(l.split()[0].split('-')[1],16)-int(l.split()[0].split('-')[0],16)==page]
    if lines:break
    assert p.poll() is None;time.sleep(.002)
   assert len(lines)==1 and not any('rwx' in l.split()[1] for l in maps.splitlines())
   address=int(lines[0].split()[0].split('-')[0],16);childlo,childhi=vdso(maps)
   with open(f'/proc/{p.pid}/mem','rb',buffering=0) as f:f.seek(address);actual=f.read(len(sdk))
   got=struct.unpack_from('<Q',actual,slot)[0]
   assert actual[:slot]==sdk[:slot] and actual[slot+8:]==sdk[slot+8:]
   assert got==(0 if mode=='f' else childlo+delta)
   if got:assert childlo<=got<childhi
   b.sendall(b'PZ22');b.shutdown(socket.SHUT_WR);assert b.recv(4)==b'ACK!' and p.wait(timeout=3)==0
  finally:
   if p.poll() is None:p.kill();p.wait()
 print(mode or 'auto','live child SDK identical except slot, RX mapping, no RWX, slot verified')
# Execute exact native bootstrap on synthetic startup stack with missing vDSO.
# This checks automatic fallback (not merely the explicit forced fallback mode).
bootraw=(R/'bootstrap.bin').read_bytes()
for role in ('writer','reader'):assert (R/role).read_bytes().endswith(bootraw)
bm=mmap.mmap(-1,len(bootraw),prot=3);bm.write(bootraw);bootbase=seal(bm,len(bootraw))
boot=C.CFUNCTYPE(C.c_void_p,C.c_void_p,C.c_int)(bootbase)
missing=(C.c_uint64*8)(1,1,0,0,6,4096,0,0)
present=(C.c_uint64*10)(1,1,0,0,6,4096,33,lo,0,0)
assert boot(C.addressof(missing),1)==None and boot(C.addressof(present),3)==None
lib.munmap.argtypes=[C.c_void_p,C.c_size_t];lib.munmap.restype=C.c_int
entry={k:int(v,16) for v,k in (x.split() for x in (R.parent/'r22d1'/'network.map').read_text().splitlines())}
for stack,mode,expected in [(missing,0,0),(present,0,want),(present,2,0)]:
 p=boot(C.addressof(stack),mode);assert p
 try:
  raw=C.string_at(p,len(sdk));assert raw[:slot]==sdk[:slot] and raw[slot+8:]==sdk[slot+8:] and struct.unpack_from('<Q',raw,slot)[0]==expected
  init=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_uint,C.c_uint,C.c_int,C.c_int)(p+entry['sdk.init'])
  send=C.CFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p,C.c_size_t)(p+entry['sdk.send'])
  a,b=socket.socketpair()
  with a,b:
   ctx=C.create_string_buffer(32);assert init(ctx,32,1,a.fileno(),0)==0 and send(ctx,b'x',1)==0 and b.recv(1)==b'x'
 finally:assert lib.munmap(p,page)==0
print('exact embedded bootstrap: absent vDSO auto fallback, required-bound rejection, present auto and forced fallback, invalid mode rejected')
