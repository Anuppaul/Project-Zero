"""Direct literal machine bytes; bounded ELF parser, no compiler/assembler."""
import importlib.util,pathlib,struct,sys,hashlib
ROOT=pathlib.Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('d1layout',ROOT.parent/'r22d1'/'layout.py')
d1=importlib.util.module_from_spec(spec);spec.loader.exec_module(d1)
Image=d1.Image
def resolver(a):
 h,L,j=a.h,a.label,a.rel
 z=lambda t:j('0f84',t);nz=lambda t:j('0f85',t)
 bad='resolve.bad';ja=lambda:j('0f87',bad);jb=lambda:j('0f82',bad)
 # resolve(base, supplied bound) -> pointer or zero. Preserve all callee-saved.
 L('resolve');h('53 55 4154 4155 4156 4157 4883ec40 4989fc 4989f5')
 h('4885ff');z(bad);h('4883fe40');jb();h('4881fe00000100');ja()
 h('4889f8 4801f0');jb()
 h('41813c247f454c46');nz(bad)
 h('6641817c24040201');nz(bad);h('41807c240601');nz(bad)
 h('41817c241003003e00');nz(bad);h('41837c241401');nz(bad)
 h('6641837c243440');nz(bad);h('6641837c243638');nz(bad)
 h('4d8b442420 450fb74c2438 4d85c9');z(bad)
 h('4183f920');ja();h('4983f840');jb()
 h('496bc138 4c01c0');jb()
 h('4c39e8');ja();h('483d00100000');ja();h('48890424')
 h('4531f6 4531ff 31ed 4d01e0')
 L('resolve.ph.loop');h('41833801');z('resolve.ph.load');h('41833802');z('resolve.ph.dynamic');j('e9','resolve.ph.next')
 L('resolve.ph.load');h('4d85f6');nz(bad);h('4183780405');nz(bad)
 h('4983780800');nz(bad);h('4983781000');nz(bad)
 h('4d8b7020 4d3b7028');nz(bad);h('4983fe40');jb();h('4d39ee');ja();j('e9','resolve.ph.next')
 L('resolve.ph.dynamic');h('4d85ff');nz(bad);h('4d8b7810 4d3b7808');nz(bad)
 h('4d85ff');z(bad);h('498b6820 493b6828');nz(bad);h('4883fd10');jb();h('f7c50f000000');nz(bad)
 L('resolve.ph.next');h('4983c038 49ffc9');nz('resolve.ph.loop')
 h('4d85f6');z(bad);h('4d85ff');z(bad)
 h('4c393424');ja() # ph end cmp [rsp],r14 (cmp [rsp],r14)
 h('4c89f8 4801e8');jb();h('4c39f0');ja()
 # r8 points dynamic record; rdx end. rbx HASH, r9 STRTAB, r10 SYMTAB, r11 STRSZ, rcx SYMENT
 h('4f8d043c 498d1428 31db 4531c9 4531d2 4531db 31c9 48c744241000000000 48c744241800000000 48c744242000000000')
 L('resolve.dyn');h('4939d0');j('0f83',bad)
 h('498b00 498b7008 4885c0');z('resolve.dyn.done')
 for tag,reg,test,mov in [(4,'hash','4885db','4889f3'),(5,'str','4d85c9','4989f1'),(6,'sym','4d85d2','4989f2'),(10,'strsz','4d85db','4989f3'),(11,'syment','4885c9','4889f1')]:
  h('4883f8'+f'{tag:02x}');z('resolve.tag.'+reg)
 for tag,name in [('f0ffff6f','versym'),('fcffff6f','verdef'),('fdffff6f','vernum')]:
  h('483d'+tag);z('resolve.tag.'+name)
 j('e9','resolve.dyn.next')
 for tag,reg,test,mov in [(4,'hash','4885db','4889f3'),(5,'str','4d85c9','4989f1'),(6,'sym','4d85d2','4989f2'),(10,'strsz','4d85db','4989f3'),(11,'syment','4885c9','4889f1')]:
  L('resolve.tag.'+reg);h(test);nz(bad);h('4885f6');z(bad);h(mov);j('e9','resolve.dyn.next')
 for name,offset in [('versym','10'),('verdef','18'),('vernum','20')]:
  L('resolve.tag.'+name);h('48837c24'+offset+'00');nz(bad);h('4885f6');z(bad);h('48897424'+offset);j('e9','resolve.dyn.next')
 L('resolve.dyn.next');h('4983c010');j('e9','resolve.dyn')
 L('resolve.dyn.done')
 h('4885db');z(bad);h('4d85c9');z(bad);h('4d85d2');z(bad);h('4983fb15');jb()
 h('4883f918');nz(bad)
 # hash header + nchain and nbucket bounded; table length must fit the RX load.
 h('4889d8 4883c008');jb();h('4c39f0');ja()
 h('498d041c 8b08 8b5004 85c9');z(bad);h('85d2');z(bad)
 h('81fa00100000');ja();h('4801d1 48c1e102 4883c108 4801d9');jb();h('4c39f1');ja()
 # validate string and symbol arrays; rdx is number of symbols.
 h('4c89c8 4c01d8');jb();h('4c39f0');ja()
 h('486bc218 4c01d0');jb();h('4c39f0');ja()
 # Validate version index table and bounded definition chain metadata.
 h('4c8b7c2410 4d85ff');z(bad);h('498d0457 4c39f8');jb();h('4c39f0');ja();h('4d01e7')
 h('488b442418 4885c0');z(bad);h('488b442420 4885c0');z(bad);h('4883f820');ja()
 # scan every symbol, compare exact NUL-terminated name. result stored stack +8.
 h('4d01e1 4d01e2 48c744240800000000')
 L('resolve.sym.loop')
 h('418b02 4c39d8');j('0f83',bad);h('4883c015 4c39d8');j('0f87','resolve.sym.next')
 # name ptr: rax = offset+21 -> subtract 21 then add strtab
 h('4883e815 4c01c8')
 h('48be5f5f7664736f5f63 483930');nz('resolve.sym.next')
 h('48be6c6f636b5f676574 48397008');nz('resolve.sym.next')
 h('81781074696d65');nz('resolve.sym.next');h('80781400');nz('resolve.sym.next')
 # exact global default defined STT_FUNC; ordinary section index, nonzero bounded size/value
 h('6641837a0412');nz(bad);h('410fb74a06 85c9');z(bad);h('81f900ff0000');j('0f83',bad)
 h('498b4208 498b4a10 4885c0');z(bad);h('4885c9');z(bad)
 h('4801c1');jb();h('4c39f1');ja()
 h('48837c240800');nz(bad);h('4c01e0 4889442408')
 # Require the exact LINUX_2.6 version definition for this symbol.
 h('410fb737 83fe02');jb();h('f7c600800000');nz(bad)
 h('488b5c2418 488b6c2420')
 L('resolve.ver.loop');h('4889d8 4883c014');jb();h('4c39f0');ja()
 h('4d8d041c 6641833801');nz(bad);h('6641397004');z('resolve.ver.match')
 h('418b4010 83f814');jb();h('4801c3');jb();h('48ffcd');nz('resolve.ver.loop');j('e9',bad)
 L('resolve.ver.match');h('664183780601');jb();h('418b400c 83f814');jb()
 h('4801d8');jb();h('4889c1 4883c108');jb();h('4c39f1');ja()
 h('418b0404 4889c1 4883c10a 4c39d9');ja();h('4c01c8')
 h('81384c494e55');nz(bad);h('817804585f322e');nz(bad);h('668178083600');nz(bad)
 L('resolve.sym.next');h('4983c218 4983c702 48ffca');nz('resolve.sym.loop')
 h('488b442408');j('e9','resolve.ret')
 L(bad);h('31c0')
 L('resolve.ret');h('4883c440 415f 415e 415d 415c 5d 5b c3')
 # aux(initial stack) -> kernel pointer. Kernel startup stack is trusted.
 L('aux');h('4885ff');z('aux.bad');h('488b07 483d00040000');j('0f87','aux.bad')
 h('48837cc70800');nz('aux.bad') # [rdi+rax*8+8] argv terminator
 h('488d74c710 b900100000')
 L('aux.env');h('48833e00');z('aux.env.end');h('4883c608 ffc9');nz('aux.env');j('e9','aux.bad')
 L('aux.env.end');h('4883c608 b940000000 4531c0 4531c9')
 L('aux.loop');h('488b06 4885c0');z('aux.end')
 h('4883f821');z('aux.sysinfo');h('4883f806');z('aux.pagesz');j('e9','aux.next')
 L('aux.sysinfo');h('4d85c0');nz('aux.bad');h('4c8b4608 4d85c0');z('aux.bad');j('e9','aux.next')
 L('aux.pagesz');h('4d85c9');nz('aux.bad');h('48817e0800100000');nz('aux.bad');h('41b901000000')
 L('aux.next');h('4883c610 ffc9');nz('aux.loop');j('e9','aux.bad')
 L('aux.end');h('4d85c0');z('aux.bad');h('4585c9');z('aux.bad');h('41f7c0ff0f0000');nz('aux.bad')
 h('4c89c7 be00000100');j('e9','resolve')
 L('aux.bad');h('31c0 c3')
def component():
 a=Image();resolver(a);return a.finish(),a.labels
if __name__=='__main__':
 out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else ROOT;out.mkdir(parents=True,exist_ok=True)
 b,m=component();(out/'resolver.bin').write_bytes(b);(out/'resolver.hex').write_text(b.hex(' ')+'\n')
 (out/'resolver.map').write_text(''.join(f'{v:04x} {k}\n' for k,v in m.items() if k in ('resolve','aux')))
 print(len(b),hashlib.sha256(b).hexdigest())
