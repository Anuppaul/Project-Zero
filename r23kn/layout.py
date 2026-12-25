"""Literal x86-64 explicit restoration using KM conflict validation."""
import hashlib,importlib.util,io,pathlib,struct,sys,tarfile
R=pathlib.Path(__file__).resolve().parent;ROOT=R.parent
spec=importlib.util.spec_from_file_location('_kh',ROOT/'r23kh/layout.py');KH=importlib.util.module_from_spec(spec);spec.loader.exec_module(KH)
I=KH.Image;imm=KH.imm
def fixture():
 archive=KH.pinned('r23a/dist/project-zero-sdk-lab-1.0.0-linux-x86_64.tar.gz',41012,'d63cdd00bd6bd747ded7381068817c3c96c74f59bb19d7b3bff29d0be119919f')
 with tarfile.open(fileobj=io.BytesIO(archive)) as t:files={ 'profile/'+m.name:(t.extractfile(m).read(),m.mode) for m in t}
 files['tools/verify-profile']=(KH.pinned('r23b/verify-profile',4877,'467aa8a2784e2f769ce98f0af1f31524740b2cd83e75a44240a1d18fe923535d'),0o755)
 files['tools/launch-static']=(KH.pinned('r23c/launch-static',3065,'a64cd8b59d5227157433d0abc47a5c5fe5a9a8237779fbc1183f409acb2c719a'),0o755)
 dirs=['','profile','tools','profile/bin','profile/data','profile/lib','profile/licenses','profile/reference','profile/tools']
 assert len(files)==33 and max(len(b) for b,_ in files.values())<65536
 return dirs,files
def layout(probe=None):
 assert probe in (None,"before-rename","after-rename","after-sync","fail-sync")
 dirs,files=fixture();parser=KH.pinned('r23kb/state-check',959,'90ea20dfe553932fe87c8ecdd2de11443eca9cd619a7200ed691da87bf17c3c5')[355:]
 a=I();h,L,j=a.h,a.label,a.rel
 z=lambda s:j('0f84',s);nz=lambda s:j('0f85',s);go=lambda s:j('e9',s);call=lambda s:j('e8',s)
 def sys(n):h('b8'+imm(n)+' 0f05')
 def neg(s='fatal'):h('4885c0');j('0f88',s)
 def zero(s='fatal'):h('4885c0');nz(s)
 def put(o):h('41898424'+imm(o))
 def putq(o):h('49898424'+imm(o))
 def get(o):h('418b8424'+imm(o))
 def getq(o):h('498b8424'+imm(o))
 def edi(o):h('418bbc24'+imm(o))
 def rsi(o):h('498db424'+imm(o))
 def rdi(o):h('498dbc24'+imm(o))
 def set(o,n):h('41c78424'+imm(o)+imm(n))
 def ptr(o,l):j('488d05',l);putq(o)
 def close(o):edi(o);sys(3)
 def st(fd,off=256):edi(fd);rsi(off);sys(5)
 def cmp(o,n):h('4181bc24'+imm(o)+imm(n))
 def exact(ctx,label,n,fail):rsi(ctx);j('488d3d',label);h('b9'+imm(n)+' f3a6');nz(fail)
 # Frame; record array is contiguous after header (256+256*160).
 P,UID,N,SEEN,POS,LEN,IDX,IDX2,FD,DROOT,DFD,MODE,SIZE,ACTUAL,COUNT,ITER,JFD,AMB,STATUS,FLAGS,NAME_LEN,RECLEN,STAGE_COUNT=range(0,92,4)
 PATH,REC,EXPECT,JPDEV,JPINO,OUTLEN=96,104,112,120,128,136
 QFD,QMODE,QFOUND,QEXPECT,QST,QDEST,QNAME,QROOT=184,188,192,208,2200,2352,2416,2480
 ST,PST,JST,MARK,STATE,NAME,DIRS,BUF,DENTS,REPORT=256,400,544,688,800,1344,1440,4096,73728,86016
 # header offsets magic[8], state u32, count u32, generation u64, flags u32, seen u32, current[44], previous[44], padding
 HSTATE,HCOUNT,HGEN,HFLAGS,HSEEN,HCUR,HPREV=REPORT+8,REPORT+12,REPORT+16,REPORT+24,REPORT+28,REPORT+32,REPORT+76
 TABLE=REPORT+256;RS=160
 # records: kind,status,role,flags,expected u64,name[64] at 24,receipt[44] at 88, zero padding.
 def recptr(index=IDX):
  get(index);h('4869c0'+imm(RS)+' 498d8404'+imm(TABLE));putq(REC)
 def recset(off,n):getq(REC);h('c780'+imm(off)+imm(n))
 def recor(off,n):getq(REC);h('8188'+imm(off)+imm(n))
 def recget(off):getq(REC);h('8b80'+imm(off))
 def recaddr(off):getq(REC);h('488d80'+imm(off))
 def recname():recaddr(24);h('4889c6');rdi(NAME);h('b940000000 f3a4')
 def amb():set(AMB,1)
 def open_dir(fd,path,output,fail):
  edi(fd);j('488d35',path) if isinstance(path,str) else rsi(path)
  h('ba00000b00 4531d2');sys(257);neg(fail);put(output)
 def checkdir(fd,fail,statbuf=ST):
  st(fd,statbuf);zero(fail);get(UID);h('413b8424'+imm(statbuf+28));nz(fail);cmp(statbuf+24,0o40700);nz(fail)
 def read(fdo,path,mode,size):
  get(fdo);put(DFD);ptr(PATH,path) if isinstance(path,str) else (rsi(path),h('4889f0'),putq(PATH))
  set(MODE,mode);set(SIZE,size);call('read');h('85c0')
 def outrec(kind):
  get(N);put(IDX);recptr();recset(0,kind);h('41ff8424'+imm(N))
 def nameclass(prefix,n,kind,exactlen=True):
  # name currently copied into zero padded NAME, length recorded. prefix compare then hex check
  next='class.next.'+str(kind)
  cmp(NAME_LEN,n+32 if not exactlen else n);nz(next);rsi(NAME);j('488d3d',prefix);h('b9'+imm(n)+' f3a6');nz(next)
  if not exactlen:
   h('b920000000');L('hex.'+str(kind));h('0fb606 83f830');j('0f82',next);h('83f839');j('0f86','hex.next.'+str(kind));h('83f861');j('0f82',next);h('83f866');j('0f87',next);L('hex.next.'+str(kind));h('48ffc6 ffc9');nz('hex.'+str(kind))
  outrec(kind);recaddr(24);h('4889c7');rsi(NAME);h('b940000000 f3a4');go('scan.next');L(next)
 # argc=3: EXPECTED RETAINED or inspect RETAINED.
 h('4989e7 4881ec00000200 4989e4 fc 4c89e7 31c0 b900400000 f348ab')
 h('49833f03');nz('fatal')
 h('498b4710 8138696e7370');nz('arg.gen.start');h('81780370656374');nz('arg.gen.start');h('80780700');nz('arg.gen.start');set(QMODE,1);go('arg.name')
 L('arg.gen.start');h('4889c6 4531c0 31c9 803e00');z('fatal')
 h('803e30');nz('arg.gen');h('807e0100');nz('fatal')
 L('arg.gen');h('0fb606 84c0');z('arg.gen.done');h('83e830 83f809');j('0f87','fatal');h('4d6bc00a');j('0f80','fatal');h('4901c0');j('0f80','fatal');h('48ffc6 ffc1 83f913');j('0f87','fatal');go('arg.gen')
 L('arg.gen.done');h('4d898424'+imm(QEXPECT))
 L('arg.name');h('498b4718 4889c6');rdi(QNAME);h('31c9')
 L('arg.copy');h('ac 84c0');z('arg.copy.end');h('83f93d');j('0f83','fatal');h('aa ffc1');go('arg.copy')
 L('arg.copy.end');h('83f92b');j('0f82','fatal')
 rsi(QNAME);j('488d3d','qprefix');h('b909000000 f3a6');nz('fatal');h('b920000000')
 L('arg.hex');h('0fb606 83f830');j('0f82','fatal');h('83f839');j('0f86','arg.hex.next');h('83f861');j('0f82','fatal');h('83f866');j('0f87','fatal');L('arg.hex.next');h('48ffc6 ffc9');nz('arg.hex')
 h('803e2d');nz('fatal');h('48ffc6 803e30');nz('arg.qgen');h('807e0100');nz('fatal')
 L('arg.qgen');h('4531c0');L('arg.qdigit');h('0fb606 84c0');z('arg.qdone');h('83e830 83f809');j('0f87','fatal');h('4d6bc00a');j('0f80','fatal');h('4901c0');j('0f80','fatal');h('48ffc6');go('arg.qdigit')
 L('arg.qdone');rdi(QDEST);j('488d35','stage');h('b90a000000 f3a4');rsi(QNAME+9);h('b920000000 f3a4')
 for fd in range(4):h('bf'+imm(fd)+' be01000000 31d2');sys(72);neg()
 h('bf04000000 beffffffff 31d2');sys(436);zero()
 sys(107);put(UID)
 h('bf03000000');j('488d35','dot');h('ba00000b00 4531d2');sys(257);neg();put(P);checkdir(P,'fatal',PST)
 edi(P);h('be06000000');sys(73);zero()
 # block SIGPIPE, no output until complete scan
 h('49c78424'+imm(160)+imm(0x1000)+' 31ff');rsi(160);h('31d2 41ba08000000');sys(14);zero()
 cmp(QMODE,1);z('inspect');call('no.live');open_dir(P,QNAME,QFD,'fatal');checkdir(QFD,'fatal',QST)
 # Active pointer regular metadata and canonical parser; absence is empty, invalid explicitly flagged.
 read(P,'active',0o100600,0xffffffff);z('state.read')
 h('83f8fe');z('state.empty');go('state.invalid')
 L('state.read');rsi(BUF);get(ACTUAL);h('89c2');call('parser');neg('state.invalid');putq(HGEN);h('49899424'+imm(144)+' 49898c24'+imm(152))
 set(HSTATE,1);getq(144);h('4889c6');rdi(HCUR);h('b92a000000 f3a4');getq(152);h('4885c0');z('scan');h('4889c6');rdi(HPREV);h('b92a000000 f3a4');go('scan')
 L('state.empty');set(HSTATE,0);go('scan')
 L('state.invalid');set(HSTATE,2);amb()
 # getdents64; bound all entries, not only recognized entries. Scan never follows names.
 L('scan');edi(P);rsi(DENTS);h('ba00200000');sys(217);h('4883f8fc');z('scan');neg();h('4885c0');z('scan.done');put(LEN);set(POS,0)
 L('scan.record');get(POS);h('413b8424'+imm(LEN));z('scan');h('498d8404'+imm(DENTS));putq(PATH);h('0fb74810 83f918');j('0f82','fatal');h('89c8');put(RECLEN);get(POS);h('01c8 413b8424'+imm(LEN));j('0f87','fatal')
 getq(PATH);h('488d7013 803e2e');nz('scan.real');h('807e0100');z('scan.next');h('807e012e');nz('scan.real');h('807e0200');z('scan.next')
 L('scan.real');h('41ff8424'+imm(SEEN));cmp(SEEN,256);j('0f87','fatal')
 # Only .pz- reserved names; exact NUL inside record, no unsafe output.
 h('813e2e707a2d');nz('scan.next');rdi(NAME);h('31c0 b908000000 f348ab');rdi(NAME);getq(PATH);h('488d7013');get(RECLEN);h('83e813 89c1 31d2')
 L('scan.name');h('85c9');z('fatal');h('8a06 84c0');z('scan.named');h('83fa3f');j('0f83','unknown');h('aa 48ffc6 ffc2 ffc9');go('scan.name')
 L('scan.named');h('41899424'+imm(NAME_LEN))
 nameclass('stage',10,1,False);nameclass('live',14,2);nameclass('done',12,3,False);nameclass('recovered',17,4,False);nameclass('kiwork',11,5);nameclass('kiretired',15,6,False);nameclass('kiquarantine',18,7,False);nameclass('pending',18,8);# active is already separately classified
 cmp(NAME_LEN,10);nz('q.class');rsi(NAME);j('488d3d','active');h('b90a000000 f3a6');z('scan.next')
 L('q.class');cmp(NAME_LEN,43);j('0f82','unknown');cmp(NAME_LEN,61);j('0f87','unknown')
 rsi(NAME);j('488d3d','qprefix');h('b909000000 f3a6');nz('unknown');h('b920000000')
 L('q.hex');h('0fb606 83f830');j('0f82','unknown');h('83f839');j('0f86','q.hex.next');h('83f861');j('0f82','unknown');h('83f866');j('0f87','unknown');L('q.hex.next');h('48ffc6 ffc9');nz('q.hex')
 h('803e2d');nz('unknown');h('48ffc6 803e30');nz('q.gen');h('807e0100');nz('unknown')
 L('q.gen');h('4531c0');L('q.digit');h('0fb606 84c0');z('q.valid');h('83e830 83f809');j('0f87','unknown');h('4d6bc00a');j('0f80','unknown');h('4901c0');j('0f80','unknown');h('48ffc6');go('q.digit')
 L('q.valid');h('4c89c0');putq(168);outrec(10);getq(168);h('4989c0');getq(REC);h('4c894010');recaddr(88);h('4889c7');j('488d35','stage');h('b90a000000 f3a4');rsi(NAME+9);h('b920000000 f3a4');recaddr(24);h('4889c7');rsi(NAME);h('b940000000 f3a4');go('scan.next')
 L('unknown');outrec(9);amb()
 L('scan.next');get(RECLEN);h('41018424'+imm(POS));go('scan.record')
 L('scan.done');get(SEEN);put(HSEEN);get(N);put(HCOUNT)
 # Journal/other residue pass. Stage pass follows so all receipt evidence is known.
 set(IDX,0);L('journal.loop');get(IDX);h('413b8424'+imm(N));z('validate.begin');recptr();recget(0);h('83f801');z('journal.next');h('83f80a');z('journal.next');h('83f802');z('fatal');h('83f804');j('0f87','residue');call('journal');go('journal.next')
 L('residue');amb();recset(4,5)
 L('journal.next');h('41ff8424'+imm(IDX));go('journal.loop')
 # Journal procedure: return status, role, flags; exact marker identity and nonce.
 L('journal');recname();open_dir(P,NAME,JFD,'journal.bad.nofd');checkdir(JFD,'journal.bad',JST)
 edi(JFD);h('be05000000');sys(73);h('4883f8f5');z('journal.busy');zero('journal.bad')
 read(JFD,'intent',0o100600,64);nz('journal.bad')
 exact(BUF,'magic.intent',8,'journal.bad')
 for x,y in [(8,PST),(16,PST+8),(24,JST),(32,JST+8)]:
  getq(BUF+x);h('493b8424'+imm(y));nz('journal.bad')
 getq(BUF+56);h('49b9feffffffffffff7f 4c39c8');j('0f87','journal.bad');putq(EXPECT)
 # retired suffix matches marker nonce. Decode via native nibble comparison.
 recget(0);h('83f802');z('nonce.ok');h('83f803');z('nonce.done');h('ba11000000');go('nonce.start')
 L('nonce.done');h('ba0c000000')
 L('nonce.start');rsi(NAME);h('4801d6 4531c0');j('4c8d0d','hexchars')
 L('nonce.loop');h('430fb68404'+imm(BUF+40)+' 89c2 c1e804 83e20f 418a0401 3a06');nz('journal.bad');h('418a0411 3a4601');nz('journal.bad');h('4883c602 41ffc0 4183f810');nz('nonce.loop')
 L('nonce.ok');getq(EXPECT);h('4989c0');getq(REC);h('4c894010')
 read(JFD,'receipt',0o100600,43);z('receipt.present');h('83f8fe');nz('journal.bad');recget(0);h('83f803');z('journal.bad');recset(4,2);amb();go('journal.close')
 L('receipt.present');exact(BUF,'stage',10,'journal.bad');h('4180bc24'+imm(BUF+42)+'0a');nz('journal.bad');rsi(BUF+10);h('b920000000')
 L('receipt.hex');h('0fb606 83f830');j('0f82','journal.bad');h('83f839');j('0f86','receipt.hex.next');h('83f861');j('0f82','journal.bad');h('83f866');j('0f87','journal.bad');L('receipt.hex.next');h('48ffc6 ffc9');nz('receipt.hex')
 recaddr(88);h('4889c7');rsi(BUF);h('b92a000000 f3a4');recset(4,1)
 cmp(HSTATE,2);z('journal.unknown');getq(EXPECT);h('48ffc0 493b8424'+imm(HGEN));nz('journal.not');rsi(BUF);rdi(HCUR);h('b92a000000 f3a6');nz('journal.not');recset(8,1);go('journal.find')
 L('journal.not');recset(8,2);go('journal.find')
 L('journal.unknown');recset(8,3)
 L('journal.find');call('find.receipt');h('85c0');nz('journal.close');recset(12,1);amb();go('journal.close')
 L('journal.busy');recset(4,4);amb();go('journal.close')
 L('journal.bad');close(JFD);L('journal.bad.nofd');recset(4,3);amb();h('c3')
 L('journal.close');close(JFD);h('c3')
 # find receipt in stage records; EAX 1 found, 0 absent. REC unchanged.
 L('find.receipt');set(IDX2,0);L('find.loop');get(IDX2);h('413b8424'+imm(N));z('find.no');h('4869c0'+imm(RS)+' 498d8404'+imm(TABLE));h('833801');nz('find.next');h('488d7818');recaddr(88);h('4889c6 b92a000000 f3a6');z('find.yes')
 L('find.next');h('41ff8424'+imm(IDX2));go('find.loop')
 L('find.no');h('31c0 c3');L('find.yes');h('b801000000 c3')
 # Stages: independent read-only exact catalog verification. Mark role from canonical state/valid receipts.
 # Validate all stage/retained records before assigning any roles.
 L('validate.begin');set(IDX,0)
 L('validate.loop');get(IDX);h('413b8424'+imm(N));z('validate.end');recptr();recget(0);h('83f801');z('validate.check');h('83f80a');nz('validate.next')
 L('validate.check');recname();call('stage.check');h('85c0');nz('validate.bad');recset(4,1);go('validate.present')
 L('validate.bad');recset(4,3);amb()
 L('validate.present');recget(0);h('83f801');nz('validate.next');cmp(HSTATE,1);nz('validate.next')
 rsi(NAME);rdi(HCUR);h('b92a000000 f3a6');nz('validate.prev');h('41838c24'+imm(HFLAGS)+'01')
 L('validate.prev');rsi(NAME);rdi(HPREV);h('b92a000000 f3a6');nz('validate.next');h('41838c24'+imm(HFLAGS)+'02')
 L('validate.next');h('41ff8424'+imm(IDX));go('validate.loop')
 L('validate.end');cmp(HSTATE,1);nz('q.begin');get(HFLAGS);h('a801');nz('validate.prev.required');amb()
 L('validate.prev.required');h('4180bc24'+imm(HPREV)+'00');z('q.begin');get(HFLAGS);h('a802');nz('q.begin');amb()
 # Retained name identity is observational. Match source name across all records.
 L('q.begin');set(IDX,0)
 L('q.loop');get(IDX);h('413b8424'+imm(N));z('stage.begin');recptr();recget(0);h('83f80a');nz('q.next')
 cmp(HSTATE,2);nz('q.known');recor(12,64);go('q.refs')
 L('q.known');getq(REC);h('488b4010 493b8424'+imm(HGEN));j('0f86','q.current');recor(12,32)
 L('q.current');recaddr(88);h('4889c6');rdi(HCUR);h('b92a000000 f3a6');nz('q.previous');recor(12,4)
 L('q.previous');recaddr(88);h('4889c6');rdi(HPREV);h('b92a000000 f3a6');nz('q.refs');recor(12,8)
 L('q.refs');set(IDX2,0)
 L('q.ref.loop');get(IDX2);h('413b8424'+imm(N));z('q.role');h('413b8424'+imm(IDX));z('q.ref.next');h('4869c0'+imm(RS)+' 498d8404'+imm(TABLE));putq(176)
 h('833801');z('q.ref.stage');h('83380a');z('q.ref.other');h('833802');j('0f82','q.ref.next');h('833804');j('0f87','q.ref.next');h('83780401');nz('q.ref.next')
 h('488d7858');recaddr(88);h('4889c6 b92a000000 f3a6');nz('q.ref.next');recor(12,16);getq(176);h('f6400c02');z('q.ref.first');h('83480c04')
 L('q.ref.first');h('83480c02');go('q.ref.next')
 L('q.ref.stage');h('488d7818');recaddr(88);h('4889c6 b92a000000 f3a6');nz('q.ref.next');recor(12,1);getq(176);h('f6400c01');z('q.ref.firststage');h('83480c02')
 L('q.ref.firststage');h('83480c01');go('q.ref.next')
 L('q.ref.other');h('488d7858');recaddr(88);h('4889c6 b92a000000 f3a6');nz('q.ref.next');recor(12,2)
 L('q.ref.next');h('41ff8424'+imm(IDX2));go('q.ref.loop')
 L('q.role');recget(4);h('83f801');nz('q.conflict');recget(12);h('85c0');nz('q.conflict');recset(8,6);go('q.next')
 L('q.conflict');recset(8,7);amb()
 L('q.next');h('41ff8424'+imm(IDX));go('q.loop')
 L('stage.begin');cmp(AMB,0);nz('fatal');getq(HGEN);h('493b8424'+imm(QEXPECT));nz('fatal')
 set(IDX,0);L('selected.loop');get(IDX);h('413b8424'+imm(N));z('fatal');recptr();recget(0);h('83f80a');nz('selected.next')
 recaddr(24);h('4889c6');rdi(QNAME);h('b940000000 f3a6');nz('selected.next');recget(4);h('83f801');nz('fatal');recget(8);h('83f806');nz('fatal');go('selected.ok')
 L('selected.next');h('41ff8424'+imm(IDX));go('selected.loop')
 L('selected.ok');call('no.live');call('source.id')
 def mark(phase):
  if probe==phase:sys(39);h('89c7 be13000000');sys(62);zero()
 mark('before-rename')
 edi(P);rsi(QNAME);h('418b9424'+imm(P)+' 4d8d9424'+imm(QDEST)+' 41b801000000');sys(316);zero()
 mark('after-rename')
 edi(P);rsi(QDEST);h('498d9424'+imm(QROOT)+' 41ba00010000');sys(262);zero();call('identity')
 if probe=='fail-sync':h('bfffffffff');sys(74);zero()
 edi(P);sys(74);zero();mark('after-sync')
 j('488d35','ack.restored');h('b909000000');go('emit.dest')
 # Inspect exact pair without mutation/history inference. QFOUND=retained exists.
 L('inspect');set(QFOUND,0)
 edi(P);rsi(QNAME);h('498d9424'+imm(QROOT)+' 41ba00010000');sys(262);h('4883f8fe');z('inspect.dest');zero()
 rsi(QNAME);rdi(NAME);h('b940000000 f3a4');call('stage.check');h('85c0');nz('fatal');set(QFOUND,1)
 L('inspect.dest');edi(P);rsi(QDEST);h('498d9424'+imm(QROOT)+' 41ba00010000');sys(262);h('4883f8fe');z('inspect.source.only');zero()
 cmp(QFOUND,0);nz('fatal');rsi(QDEST);rdi(NAME);h('b940000000 f3a4');call('stage.check');h('85c0');nz('fatal')
 j('488d35','ack.observed');h('b90f000000');go('emit.dest')
 L('inspect.source.only');cmp(QFOUND,1);nz('fatal');j('488d35','ack.retained');h('b909000000');rdi(2752);h('f3a4');rsi(QNAME)
 L('emit.qchar');h('ac 84c0');z('emit.end');h('aa');go('emit.qchar')
 L('emit.dest');rdi(2752);h('f3a4');rsi(QDEST);h('b92a000000 f3a4')
 L('emit.end');h('b00a aa');rsi(2752);h('4829f7 4889fa');call('emit');go('success')
 L('emit');h('4989f5 4189d6');L('emit.loop');h('4585f6');z('emit.done');h('bf01000000 4c89ee 4489f2');sys(1);h('4883f8fc');z('emit.loop');h('4885c0');j('0f8e','fatal');h('4901c5 4129c6');go('emit.loop');L('emit.done');h('c3')
 L('source.id');edi(P);rsi(QNAME);h('498d9424'+imm(QROOT)+' 41ba00010000');sys(262);zero()
 L('identity')
 for off in (0,8,24):getq(QST+off);h('493b8424'+imm(QROOT+off));nz('fatal')
 h('c3')
 L('no.live');edi(P);j('488d35','live');h('498d9424'+imm(QROOT)+' 41ba00010000');sys(262);h('4883f8fe');nz('fatal');h('c3')
 L('success');h('31ff');go('exit');L('fatal');h('bf01000000');L('exit');sys(60);h('0f0b')
 # read: return 0 on exact regular read; -2 missing, -1 invalid. Size -1 means 1..512 bytes.
 L('read');edi(DFD);getq(PATH);h('4889c6 498d9424'+imm(2000)+' 41ba00010000');sys(262);h('4883f8fe');z('read.return');zero('read.invalid.nofd')
 get(UID);h('413b8424'+imm(2028));nz('read.invalid.nofd');get(MODE);h('413b8424'+imm(2024));nz('read.invalid.nofd');h('4983bc24'+imm(2016)+'01');nz('read.invalid.nofd')
 edi(DFD);getq(PATH);h('4889c6 ba00080a00 4531d2');sys(257);neg('read.invalid.nofd');put(FD);st(FD);zero('read.invalid')
 for off in (0,8,24,48):
  getq(2000+off);h('493b8424'+imm(ST+off));nz('read.invalid')
 get(UID);h('413b8424'+imm(ST+28));nz('read.invalid');get(MODE);h('413b8424'+imm(ST+24));nz('read.invalid');h('4983bc24'+imm(ST+16)+'01');nz('read.invalid')
 getq(ST+48);h('4885c0');j('0f88','read.invalid');h('483d00000100');j('0f87','read.invalid');put(ACTUAL);cmp(SIZE,0xffffffff);z('read.variable');get(SIZE);h('413b8424'+imm(ACTUAL));nz('read.invalid');go('read.data')
 L('read.variable');cmp(ACTUAL,0);z('read.invalid');cmp(ACTUAL,512);j('0f87','read.invalid')
 L('read.data');edi(FD);rsi(BUF);get(ACTUAL);h('89c2 4531d2');sys(17);h('4883f8fc');z('read.data');h('413b8424'+imm(ACTUAL));nz('read.invalid');close(FD);zero('read.invalid.nofd');h('31c0 c3')
 L('read.invalid');close(FD);L('read.invalid.nofd');h('b8ffffffff');L('read.return');h('c3')
 # Stage exact directory topology, metadata and full content. No stage executable launched.
 L('stage.check')
 for i in range(len(dirs)):set(DIRS+4*i,0xffffffff)
 open_dir(P,NAME,DIRS,'stage.fail');checkdir(DIRS,'stage.fail')
 cmp(QMODE,1);z('stage.root.ok');rsi(NAME);rdi(QNAME);h('b940000000 f3a6');nz('stage.root.ok')
 for off in (0,8,24):getq(QST+off);h('493b8424'+imm(ST+off));nz('stage.fail')
 L('stage.root.ok')
 for i,p in enumerate(dirs):
  if i:
   pp,_,base=p.rpartition('/');open_dir(DIRS+4*dirs.index(pp),'dir.'+str(i),DIRS+4*i,'stage.fail');checkdir(DIRS+4*i,'stage.fail')
  count=sum(x.rpartition('/')[0]==p for x in dirs[1:])+sum(x.rpartition('/')[0]==p for x in files)
  get(DIRS+4*i);put(DFD);set(COUNT,count);call('dir.count');h('85c0');nz('stage.fail')
 for i,(p,(b,m)) in enumerate(files.items()):
  read(DIRS+4*dirs.index(p.rpartition('/')[0]),'file.'+str(i),0o100000|m,len(b));nz('stage.fail')
  rsi(BUF);j('488d3d','bytes.'+str(i));h('b9'+imm(len(b))+' f3a6');nz('stage.fail')
 set(STATUS,0);go('stage.cleanup');L('stage.fail');set(STATUS,1)
 L('stage.cleanup')
 for i in range(len(dirs)):
  cmp(DIRS+4*i,0xffffffff);z('dir.skip.'+str(i));close(DIRS+4*i);L('dir.skip.'+str(i))
 get(STATUS);h('c3')
 # directory count using separate fixed buffer (scan is complete, no parent cursor needed).
 L('dir.count');edi(DFD);rsi(DENTS);h('ba00200000');sys(217);h('4883f8fc');z('dir.count');neg('count.bad');h('4885c0');z('count.end')
 h('4989c0');rsi(DENTS);h('4989f1');L('count.record');h('4983f818');j('0f82','count.bad');h('410fb74110 83f818');j('0f82','count.bad');h('4c39c0');j('0f87','count.bad')
 h('418079132e');nz('count.entry');h('4180791400');z('count.next');h('418079142e');nz('count.entry');h('4180791500');z('count.next')
 L('count.entry');cmp(COUNT,0);z('count.bad');h('41ff8c24'+imm(COUNT))
 L('count.next');h('4901c1 4929c0');nz('count.record');go('dir.count')
 L('count.end');cmp(COUNT,0);nz('count.bad');h('31c0 c3');L('count.bad');h('b801000000 c3')
 L('parser');a.b.extend(parser)
 for label,b in [('dot',b'.'),('ack.restored',b'RESTORED '),('ack.retained',b'RETAINED '),('ack.observed',b'OBSERVED_STAGE '),('magic.intent',b'PZKJ001\0'),('active',b'.pz-active'),('stage',b'.pz-stage-'),('qprefix',b'.pz-kl-q-'),('live',b'.pz-kj-install'),('done',b'.pz-kj-done-'),('recovered',b'.pz-kj-recovered-'),('kiwork',b'.pz-ki-work'),('kiretired',b'.pz-ki-retired-'),('kiquarantine',b'.pz-ki-quarantine-'),('pending',b'.pz-active.pending'),('intent',b'.pz-kj-intent'),('receipt',b'.pz-kj-staged'),('hexchars',b'0123456789abcdef')]:
  L(label);a.b.extend(b+b'\0')
 for i,p in enumerate(dirs[1:],1):L('dir.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0')
 for i,(p,(b,m)) in enumerate(files.items()):
  L('file.'+str(i));a.b.extend(p.rpartition('/')[2].encode()+b'\0');L('bytes.'+str(i));a.b.extend(b)
 code=a.finish();size=176+len(code)
 return struct.pack('<16sHHIQQQIHHHHHH',b'\x7fELF\x02\x01\x01'+b'\0'*9,2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)+struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,size,size,4096)+struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16)+code
if __name__=='__main__':
 p=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R/'restore-native';b=layout();p.write_bytes(b);p.chmod(0o755);print(len(b),hashlib.sha256(b).hexdigest())
