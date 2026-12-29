"""Reviewed literal native SDK capacity evolution; external layout only.
Preserve exact R26-A link/inspect stages and SHA-256 compression round code.
"""
import sys,hashlib,tarfile,json
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,elf,imm,emit
ARCHIVE=ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz"
SDK_PIN="6cebef8720686b2b95f59788b2ff8864f6a6a4ed3b5bc72c60bdbe36723d02cb"
PINS={"link":(2656,1625,"70b6ac324c2057a17430ffb351045fe6b5599db43c871d5a84387e306b6727cc"),"inspect":(4281,1784,"5510093c581afaa926c399c1266c84af935c7b88a2a8bb7f393c014166e217ae"),"sha":(6072,965,"e75ff9cb9dd3f8da829c9e31624561cd99e8bf40fc3018a8b50ea81a949af000")}
def sha(b):return hashlib.sha256(b).hexdigest()
def frozen():
    with tarfile.open(ARCHIVE) as tf:b=tf.extractfile("bin/pz-sdk").read()
    assert len(b)==7037 and sha(b)==SDK_PIN;return b
def blobs():
    b=frozen();out={}
    for name,(off,size,digest) in PINS.items():
        q=b[off:off+size];assert len(q)==size and sha(q)==digest
        if name!="sha":out[name]=q
    return out
def sha_code(expanded=True):
    offset,size,digest=PINS["sha"];b=frozen()[offset:offset+size]
    assert sha(b)==digest
    # The routine uses a fixed 456-byte scratch frame, traverses 64-byte
    # blocks, and stores a 64-bit bit length. Only the initial bound changes.
    assert b[0x12:0x19]==bytes.fromhex("4881fe00001000")
    if expanded:b=b[:0x15]+bytes.fromhex("00008000")+b[0x19:]
    return b
def profile(expanded):
    if not expanded:return (0x1000,0x204000,0x206000,0x310000,0x420000,0x430000,0x100000,64)
    # 1024 ordinal pointers: [0x100,0x2100). Request <= 8MiB catalog +
    # 1MiB literal + framing. Disjoint layout, output, report buffers.
    p=(0x4000,0x904000,0x909000,0xa0c000,0xb0d000,0xb0e000,0x800000,1024)
    i,cap,lay,out,rep,extent,cat,count=p
    assert 0x100+count*8<=i and i+cap<=lay and lay+0x102000<=out and out+0x100001<=rep and rep+81<=extent
    assert 40+cat+32*56+256*24+0x100000<cap
    return p
def layout(expanded=True):
 IN,CAP,LAY,OUT,REPORT,MAP,CATALOG,COUNT=profile(expanded)
 a=Image();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);jb=lambda s:j('0f82',s);ja=lambda s:j('0f87',s);jbe=lambda s:j('0f86',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s);neg=lambda s:j('0f88',s)
 def sc(n):h('b8'+imm(n)+' 0f05')
 def lea(reg,off):h(reg+imm(off))
 def rip(reg,label):j(reg,label)
 b=blobs()
 h('fc 48833c2402');nz('usage');h('4c8b642410')
 for fd in range(3):
  h('bf'+imm(fd)+' be01000000');sc(72);h('4885c0');neg('io')
 h('31ff be'+imm(MAP)+' ba03000000 41ba22000000 49c7c0ffffffff 4531c9');sc(9);h('4885c0');neg('io');h('4989c7')
 # Trusted pin exactly 64 lowercase hex chars (argv contains no catalog-supplied trust).
 lea('498dbf',0x90);h('b920000000')
 L('pin.loop');h('410fb60424');call('nibble');h('c0e004 88c2 410fb6442401');call('nibble');h('08d0 aa 4983c402 ffc9');nz('pin.loop')
 h('41803c2400');nz('usage')
 h('31ff');lea('498db7',IN);h('ba'+imm(CAP));call('readall');h('4883f8fe');z('bad');h('4885c0');neg('io');h('4883f828');jb('bad');h('498907')
 lea('498d9f',IN);h('813b505a5344');nz('bad');h('817b044b303100');nz('bad');h('837b0801');nz('bad');h('837b2400');nz('bad')
 h('8b430c 83f818');jb('bad');h('3d'+imm(CATALOG));ja('bad');h('41894708')
 h('8b4310 85c0');z('bad');h('83f820');ja('bad');h('41894710')
 h('8b4314 3d00010000');ja('bad');h('6bc018 41894714')
 h('8b4320 3d00001000');ja('bad');h('41894718')
 # Exact framing before hash: cat, request descriptors, relocs, literal data.
 h('488d4328 49894720 418b4f08 4801c8 49894728 49894748 418b4f10 6bc938 4801c8 418b4f14 4801c8 49894760 418b4f18 4801c8 4829d8 493b07');nz('bad')
 h('498b7f20 418b7708');lea('498d97',0xb0);call('sha256');h('85c0');nz('io')
 lea('498db7',0xb0);lea('498dbf',0x90);h('b920000000 f3a6');nz('pin.bad')
 # catalog header and exact descriptor/payload extent.
 h('498b4720 8138505a4341');nz('cat.bad');h('81780454303100');nz('cat.bad');h('83780801');nz('cat.bad');h('83781400');nz('cat.bad')
 h('8b480c 85c9');z('cat.bad');h('81f9'+imm(COUNT) if expanded else '83f940');ja('cat.bad');h('41894f30 8b5010 85d2');z('cat.bad');h('81fa'+imm(CATALOG));ja('cat.bad');h('41895734')
 h('6bc938 83c118 01d1 413b4f08');nz('cat.bad')
 h('4c8d6018 418b4f30 6bc938 4d8d2c0c 4531f6 41c787d000000000000000')
 L('cat.loop');h('453b7730');z('cat.done')
 h('418b0424 413b87d0000000');jbe('cat.bad');h('418987d0000000 41837c240400');z('cat.bad')
 h('418b442408 85c0');z('cat.bad');h('3d00001000');ja('cat.bad')
 h('418b4c240c 85c9');z('cat.bad');h('81f900100000');ja('cat.bad');h('8d51ff 85ca');nz('cat.bad')
 h('41837c241001');ja('cat.bad');h('41837c241400');nz('cat.bad')
 h('498d540500 493b5728');ja('cat.bad')
 # remember exact byte pointer by entry ordinal, hash every entry.
 h('4f89acf700010000 4c89ef 89c6');lea('498d97',0xb0);call('sha256');h('85c0');nz('io')
 lea('498db7',0xb0);h('498d7c2418 b920000000 f3a6');nz('cat.bad')
 h('418b442408 4901c5 4983c438 41ffc6');go('cat.loop')
 L('cat.done');h('4d3b6f28');nz('cat.bad')
 # PZLAY02 header and relocation record copy.
 lea('498daf',LAY);h('c74500505a4c41 c7450459303200 8b4310 894508 8b4314 89450c 8b4318 894510 8b431c 894514 c7451c00000000')
 h('498b7748 418b4f10 6bc938 4801ce 418b4f10 c1e104 488d7c0d20 418b4f14 f3a4 49897f58 488d4520 49894750 418b4710 41894768 41c7476c00000000')
 L('select.loop');h('41837f6800');z('select.done');h('4d8b6748 4d8b6f50 418b0424 85c0');z('literal')
 # linear bounded search catalog (sorted unique IDs validated).
 h('4d8b4720 4983c018 418b4f30 31d2')
 L('find');h('85c9');z('select.bad');h('413b00');z('found');h('4983c038 ffc2 ffc9');go('find')
 L('found');h('418b4004 4139442404');nz('select.bad');h('418b4008 4139442408');nz('select.bad');h('413944240c');nz('select.bad')
 h('418b400c 4139442410');nz('select.bad');h('418b4010 4139442414');nz('select.bad')
 h('498d7018 498d7c2418 b920000000 f3a6');nz('select.bad')
 h('498bb4d700010000 418b4c2408');go('selected')
 L('literal');h('41837c240400');nz('select.bad');h('418b4c2408 81f900001000');ja('bad');h('498b7760 488d040e 4c29f8 482d'+imm(IN)+' 493b07');ja('bad')
 h('488d040e 49894760 4989b780000000 41898f88000000 4889f7 89ce');lea('498d97',0xb0);call('sha256');h('85c0');nz('io')
 lea('498db7',0xb0);h('498d7c2418 b920000000 f3a6');nz('literal.bad')
 h('498bb780000000 418b8f88000000')
 L('selected');h('418b476c 01c8 3d00001000');ja('bad');h('4189476c 4989b780000000 41898f88000000')
 h('498d742408 4c89ef b910000000 f3a4 49897f50 498bb780000000 498b7f58 418b8f88000000 f3a4 49897f58 4983474838 41ff4f68');go('select.loop')
 L('select.done');h('498b4760 4c29f8 482d'+imm(IN)+' 493b07');nz('bad')
 h('418b476c 894518 498b4758 4829e8 49894770')
 # exact existing native linker and inspector; output only after both succeed.
 rip('488d3d','link');h('be'+imm(len(b['link'])));lea('498d97',LAY);h('418b4f70');lea('4d8d87',OUT);h('41b900001000');call('stage');h('4885c0');neg('link.bad');h('49894778')
 rip('488d3d','inspect');h('be'+imm(len(b['inspect'])));lea('498d97',OUT);h('418b4f78');lea('4d8d87',REPORT);h('41b950000000');call('stage');h('4883f850');nz('inspect.bad')
 h('bf01000000');lea('498db7',OUT);h('418b5778');call('writeall');h('85c0');nz('io');h('31ff');go('exit')
 for name,n in [('usage',1),('bad',2),('io',3),('pin.bad',4),('cat.bad',5),('select.bad',6),('literal.bad',7),('link.bad',8),('inspect.bad',9)]:
  L(name);h('bf'+imm(n));go('exit')
 L('exit');sc(60);h('0f0b')
 L('nibble');h('3c30');jb('usage');h('3c39');jbe('digit');h('3c61');jb('usage');h('3c66');ja('usage');h('2c57 c3');L('digit');h('2c30 c3')
 # Reuse exact R25-E native memfd I/O and stage helper instruction bytes, with no receiver mode used.
 L('readall');h('4989f0 4989d1')
 L('read.loop');h('4885d2');z('read.full');h('31c0 0f05 4883f8fc');z('read.loop');h('4885c0');neg('read.bad');z('read.done');h('4801c6 4829c2');go('read.loop')
 L('read.done');h('4c89c8 4829d0 c3')
 L('read.bad');h('48c7c0ffffffff c3');L('read.full');h('48c7c0feffffff c3')
 L('writeall');h('4885d2');z('write.done')
 L('write.loop');sc(1);h('4883f8fc');z('write.loop');h('4885c0');j('0f8e','write.bad');h('4801c6 4829c2');nz('write.loop')
 L('write.done');h('31c0 c3');L('write.bad');h('b801000000 c3')
 # stage(tool, size, input, length, output, cap): local stack, three CLOEXEC memfds.
 L('stage');h('53 55 4154 4155 4156 4883ec60 48893c24 89742408 4889542410 894c2418 4c89442420 44894c2428 c7442430ffffffff c7442434ffffffff c7442438ffffffff')
 for off in (0x30,0x34,0x38):
  rip('488d3d','memname');h('be03000000');sc(319);h('4885c0');neg('stage.bad');h('894424'+f'{off:02x}')
 # fill executable and input, seal executable, seek input
 h('8b7c2430 488b3424 8b542408');call('writeall');h('85c0');nz('stage.bad')
 h('8b7c2430 be09040000 ba0f000000');sc(72);h('4885c0');neg('stage.bad')
 h('8b7c2434 488b742410 8b542418');call('writeall');h('85c0');nz('stage.bad')
 h('8b7c2434 31f6 31d2');sc(8);h('4885c0');neg('stage.bad')
 sc(57);h('4885c0');neg('stage.bad');z('child');h('8944243c')
 L('wait');h('8b7c243c 488d742440 31d2 4531d2');sc(61);h('4883f8fc');z('wait');h('4885c0');neg('stage.bad');h('837c244000');nz('stage.bad')
 h('8b7c2438 31f6 31d2');sc(8);h('4885c0');neg('stage.bad')
 h('8b7c2438 488b742420 8b542428 ffc2');call('readall');h('4885c0');neg('stage.bad');go('stage.finish')
 L('stage.bad');h('48c7c0ffffffff')
 L('stage.finish');h('4889442448')
 for off in (0x30,0x34,0x38):
  h('8b7c24'+f'{off:02x}'+' 85ff');neg('close'+str(off));sc(3);L('close'+str(off))
 h('488b442448 4883c460 415e 415d 415c 5d 5b c3')
 L('child');h('8b7c2434 31f6');sc(33);h('4885c0');neg('child.bad')
 h('8b7c2438 be01000000');sc(33);h('4885c0');neg('child.bad')
 rip('488d05','memname');h('4889442450 48c744245800000000 488d542450')
 h('8b7c2430');rip('488d35','empty');h('4531d2 41b800100000');sc(322)
 L('child.bad');h('bf7f000000');sc(60);h('0f0b')
 for name,data in b.items():L(name);a.b.extend(data)
 L('memname');a.b.extend(b'pzsdk\0');L('empty');h('00')
 L('sha256');a.b.extend(sha_code(expanded))
 return elf(a.finish())
def build(out):
    out.mkdir(parents=True,exist_ok=True)
    # Rebuild legacy using same source to prove unchanged literal base.
    assert layout(False)==frozen()
    elf_bytes=layout();emit(out/"pz-sdk-expanded",elf_bytes)
    (out/"pz-sdk-expanded.hex").write_text(elf_bytes.hex()+"\n")
    b=sha_code();(out/"sha256-large.bin").write_bytes(b);(out/"sha256-large.hex").write_text(b.hex()+"\n")
    print("expanded native selector",len(elf_bytes),sha(elf_bytes))
    print("large SHA-256",len(b),sha(b))
if __name__=="__main__":build(Path(sys.argv[1]))
