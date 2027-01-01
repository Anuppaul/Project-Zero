"""Resident PZFS driver. Literal x86-64 instructions and image fixups only."""
import sys,struct,hashlib,zlib
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43i'))
import native43i as i
import native43d,abi42 as abi,board,driver38,storage38,link42
from registry_abi import d,q,NV
from native43i import FIRST,STRIDE,SLOT,DATA
from contextlib import contextmanager
# Only in the locked signed profile, where db_request is permanently denied.
D=abi.OUT
MM=0x110200000
M=D+0x10000
TMP=D+0x31000
BUF=D+0x60000
CHECK=D+0x61000
BLOCK=D+0x62000
assert M+SLOT<=TMP and TMP+SLOT<=BUF and BLOCK+4096<=abi.LIMIT
STATE=D+0x1000
MOUNT,STAGE,OP,NS,LBA,LEFT,KIND,ADDR,CHUNK,RESULT,MASK,INSERT,ROW,OFFSET,PAGE,POS,NUM,INDEX,FREE,DESIRED,START,NEED,OLD,SRC,DST,BAD,HEALTH,TOTAL,SCAN,HEADER=range(STATE,STATE+30*8,8)
ROOT=STATE+256
CHAIN=ROOT+32
NEXT=CHAIN+64
HASH=NEXT+32
IN=D+0x2000
OUT=IN+512
NAME=IN+256
GEN,QUOTA,USED,ENT,END=M+40,M+48,M+52,M+512,M+SLOT
SIZE=0x4000000
def sha(x):return hashlib.sha256(x).digest()

def expected(pair,n):
    # Signed disk layout contract. Neither copy supplies addresses to the driver.
    from lab43h import headers
    old=headers(n,b'x',pair)
    entry=struct.pack('<16s16sQQQ72s',i.TYPE,pair,FIRST,n-34,0,'PZFS User'.encode('utf-16le'))
    table=old['front'][512:768]+entry+bytes(16384-384)
    def fix(src):
        x=bytearray(src)
        struct.pack_into('<I',x,88,zlib.crc32(table))
        x[16:20]=bytes(4)
        struct.pack_into('<I',x,16,zlib.crc32(x[:92]))
        return bytes(x)
    return {'front':sha(fix(old['front'][:512])+table),'rear':sha(table+fix(old['rear'][-512:])),
            'identity':pair+struct.pack('<II',i.capacity(n),DATA),'claim':old['publish'],
            'stamp':b'PZFSI001','prefix':b'PZFSI001','suffix':i.g.ARCHIVE+i.g.ROOT+b'\x0e'+i.g.END+
            struct.pack('<III',FIRST,DATA,i.capacity(n))}

def controller(a,n,eui):
    # Reuse the R38 SQ/CQ, phase tags and timeouts with separate labels,
    # DMA pages, BAR mapping and Identify contract for the release controller.
    class Stop(Exception):pass
    class Queue:
        skip=False
        def l(self,k):
            if k=='nv_export':raise Stop
            a.l('j_'+k)
            # A queue timeout or completion error requires reinitialization.
            # Never submit a fallback command into an uncertain queue.
            if k=='nv_err':a.h('c785c000000009000080')
        def r(self,op,k):
            if not self.skip:a.r(op,'j_'+k)
        def h(self,s):
            if self.skip:
                if s!='c785c0000000'+d(9):return
                self.skip=False
            if s.endswith('49898700d41200 0f20d8 0f22d8'):s=s.replace('49898700d41200','49898708d41200')
            if b'PZ38-LAB'.hex() in s:s=s.replace(b'PZ38-LAB'.hex(),b'PZ43G-LA'.hex())
            if s.startswith('488dbd0c900000'):
                a.h('80bd0c90000042');a.r('0f85','j_nv_fail')
                s='488dbd0d900000 b020 6a0b59 f3ae'
            if s.startswith('488b8500900000 488985d0000000'):
                a.h('48b8'+eui.to_bytes(8,'big').hex()+'48398578900000');a.r('0f85','j_nv_fail')
                s='488b8500900000 488985d0000000 48ba'+q(n)+'4839d0'
            if s=='c785c0000000'+d(7):
                a.h('31db b806000000');a.r('e8','j_nv_new')
                a.h('488d8500900000 48894718 c7470402000000');a.r('e8','j_nv_submit')
                a.h('85c0');a.r('0f85','j_nv_fail')
                a.h('48b8'+(eui^1).to_bytes(8,'big').hex()+'48398578900000');a.r('0f85','j_nv_fail')
                a.h('48b8'+q(n-33-FIRST+8)+'48398500900000');a.r('0f85','j_nv_fail')
                a.h('0fb6851a900000 83e01f 6683bc858090000000');a.r('0f85','j_nv_fail')
                a.h('80bc858290000009');a.r('0f85','j_nv_fail')
                self.skip=True
                return
            if s=='c785c0000000'+d(9):a.l('j_online')
            a.h(s)
    try:storage38.emit(Queue(),MM)
    except Stop:pass
    assert 'j_online' in a.labels

def emit(a,n,eui,pair):
    h,L,r=a.h,a.l,a.r
    def c(k):r('e8','j_'+k)
    def go(k):r('e9','j_'+k)
    def lab(k):L('j_'+k)
    def br(cc,k='bad'):r('0f'+cc,'j_'+k)
    def call(k):c(k);h('85c0');br('85')
    def val(x,v):h('41c787'+d(x)+d(v))
    def load(x):h('418b87'+d(x))
    def save(x):h('418987'+d(x))
    def eq(x,k):h('4181bf'+d(x)+d(k))
    def src(x):
        if isinstance(x,int):h('498db7'+d(x))
        else:r('488d35','j_'+x)
    def dst(x):h('498dbf'+d(x))
    def cp(x,y,k):src(x);dst(y);h('b9'+d(k)+'f3a4')
    def clear(x,k):dst(x);h('31c0 b9'+d(k//8)+'f348ab')
    def same(x,y,k,fail='bad'):src(x);dst(y);h('b9'+d(k)+'f3a6');br('85',fail)
    def digest(x,length,y):
        h('498d8f'+d(x)+'ba'+d(length)+'4d8d87'+d(y));r('e8','n_sha256')
    def ok():h('31c0 c3')
    def phase(k):val(STAGE,k)
    def transfer(ns,lba,size,at,write=False,soft=False):
        val(NS,ns)
        if isinstance(lba,tuple):
            load(lba[0]);h('05'+d(FIRST if ns==1 else 8));br('82');save(LBA)
        else:val(LBA,lba)
        val(LEFT,size);val(KIND,1 if write else 2)
        h('498d87'+d(at)+'498987'+d(ADDR))
        (c if soft else call)('io')
    # Dispatch after desktop capability, task identity, generation and CR3 checks.
    sites=[idx for idx,(_,k) in enumerate(a.fix) if k=='desktop_file']
    assert len(sites)==1
    pos,_=a.fix[sites[0]]
    a.fix[sites[0]]=pos,'j_dispatch'
    lab('dispatch')
    # HID usage 75/78 were reserved in the original USB translation table.
    for usage,scan in ((75,0x149),(78,0x151)):
        at=len(a.raw)+a.labels['usage38']-a.labels['j_dispatch']+usage*2
        assert a.raw[at:at+2]==bytes(2)
        struct.pack_into('<H',a.raw,at,scan)
    h('83bdd800000020');r('0f82','desktop_file')
    h('9c fa fc 53 55 4154 4155 4156')
    h('488db500010000');dst(IN+256);h('b918000000 f348a5')
    h('488db5200e0000');dst(IN);h('b908000000 f348a5')
    h('8b8590000000');save(IN+64)
    h('8b85d8000000');save(OP)
    # In binary mode copy decoded bytes only. The user's draft survives
    # a failed allocation and the private text cursor stays consistent.
    h('83f825');br('85','arguments')
    h('83bdf000000001');br('85','arguments')
    h('41d1af'+d(IN+64));cp(NAME+128,NAME,64)
    lab('arguments')
    h('0f20d8 50 498d87'+d(0x123000)+'0f22d8 498daf'+d(D))
    phase(1);c('serve');save(RESULT)
    h('58 0f22d8 415e 415d 415c 5d 5b')
    eq(RESULT,0);br('85','skip_reply')
    src(OUT);h('488dbd200e0000 b93c000000 f348a5')
    lab('skip_reply')
    load(RESULT);h('4898 9d');r('e9','pool_return')
    lab('bad');h('6afb58 c3')
    lab('serve')
    clear(OUT,480)
    eq(OP,32);br('84','mount')
    eq(OP,33);br('84','unmount')
    eq(MOUNT,1);br('85')
    call('root_check')
    same(GEN,IN,8)
    go('ops')
    lab('unmount')
    val(MOUNT,0);clear(M,SLOT);clear(TMP,SLOT);clear(BUF,3*4096);clear(ROOT,288);clear(IN,512)
    ok()
    lab('mount')
    val(MOUNT,0)
    phase(2)
    eq(0x192028,256);br('85')
    src(0x192100);h('418b8f'+d(0x192008)+'ffc9 81f9ff000000');br('87')
    h('ffc1')
    lab('search')
    h('813e00580080');br('84','found')
    h('4883c62c ffc9');br('85','search');go('bad')
    lab('found');phase(3)
    h('817e04'+d(0x00101b36));br('85')
    h('8b4608 c1e808 3d02080100');br('85')
    h('8b460c 83e006 83f806');br('85')
    h('f7461000007f00');br('85')
    h('488b4614 89c2 81e2ff3f0000 83fa04');br('85')
    h('4889c2 48c1ea20 85d2');br('84')
    h('81fa00010000');br('83')
    h('4883e0f0 48894520')
    phase(4);call('nv_init')
    phase(5)
    for key,at in [('front',1),('rear',n-33)]:
        transfer(1,at,16896,TMP);digest(TMP,16896,HASH);same(key,HASH,32)
    transfer(1,100000,512,TMP);same('claim',TMP,512)
    phase(6);call('spent')
    cp('prefix',CHAIN,8);cp(NV+16,CHAIN+8,32);cp('suffix',CHAIN+40,56)
    digest(CHAIN,96,HASH)
    transfer(2,0,512,TMP)
    h('48b8'+b'PZCOPY4I'.hex()+'493987'+d(TMP));br('85')
    same(HASH,TMP+8,32)
    phase(7);call('read');cp(NV+16,ROOT,32)
    val(MASK,0)
    for ns in (1,2):
        for index in range(2):
            nxt='skip_'+str(ns)+str(index)
            transfer(ns,(FIRST if ns==1 else 8)+index*STRIDE,SLOT,TMP,soft=True)
            h('85c0');br('85',nxt)
            cp(TMP,CHAIN,32);digest(TMP,SLOT,CHAIN+32);digest(CHAIN,64,NEXT)
            same(NEXT,ROOT,32,nxt)
            same('stamp',TMP+32,8);same('identity',TMP+56,24)
            load(TMP+40);h('ffc8 83e001 83f8%02x'%index);br('85')
            cp(TMP,M,SLOT);h('41838f'+d(MASK)+'%02x'%ns)
            lab(nxt)
    phase(8);eq(D+0xc0,9);br('85');eq(MASK,0);br('84')
    load(QUOTA);h('3d'+d(i.capacity(n)));br('87')
    h('413b87'+d(USED));br('82')
    val(MOUNT,1);val(IN+8,0);go('list')
    lab('root_check');call('read');same(ROOT,NV+16,32);ok()
    for key,packet,length in [('read',i.NV['READ'],53),('spent',i.g.READ,53),('extend',i.NV['EXTEND'],19)]:
        lab(key);h('9c fa 53 56 57 4154 fc 41bc'+d(length))
        cp('wire_'+key,NV,len(packet))
        if key=='extend':cp(CHAIN+32,NV+len(packet),32)
        src(NV);h('ba'+d(65 if key=='extend' else 35));r('e9','tis_submit')
        lab('wire_'+key);a.raw.extend(packet)
    # No disk-supplied DMA addresses. Transfer at most one aligned page per
    # request. Every write includes an explicit flush and separate readback.
    lab('io')
    load(NS);h('ffc8 83f801');br('87')
    load(LEFT);h('85c0');br('84')
    h('a9ff010000');br('85')
    h('c1e809 410387'+d(LBA));br('82')
    eq(NS,2);br('84','second')
    h('3d'+d(n));br('87')
    eq(KIND,2);br('84','io_ready')
    h('3d'+d(n-33));br('87')
    eq(LBA,FIRST);br('82')
    go('io_ready')
    lab('second')
    h('3d'+d(n-33-FIRST+8));br('87')
    eq(KIND,2);br('84','io_ready')
    eq(LBA,8);br('82')
    lab('io_ready');eq(D+0xc0,9);br('85')
    h('49bc'+q(MM))
    lab('batch')
    load(LEFT);h('b900100000 39c8 0f47c1');save(CHUNK)
    load(KIND);c('request')
    h('85c0');br('85')
    eq(KIND,2);br('84','advance')
    h('31c0');call('request')
    h('b802000000');call('request')
    h('498bb7'+d(ADDR));dst(CHECK);h('418b8f'+d(CHUNK)+'f3a6');br('85')
    lab('advance')
    load(CHUNK);h('490187'+d(ADDR)+'412987'+d(LEFT));br('84','complete')
    h('c1e809 410187'+d(LBA));go('batch')
    lab('complete');ok()
    lab('request')
    h('bb01000000');c('nv_new')
    load(NS);h('894704 803f00');br('84','submit')
    h('498b87'+d(ADDR)+'803f02');br('85','prp')
    eq(KIND,1);br('85','prp')
    h('498d87'+d(CHECK))
    lab('prp');h('48894718')
    load(LBA);h('894728')
    load(CHUNK);h('c1e809 ffc8 894730')
    lab('submit');go('nv_submit')
    controller(a,n,eui)
    # The manager supplies only a generation, visible index, range and bytes.
    # Pointers and extents are always derived in the supervisor.
    def row():h('498b9f'+d(ROW))
    def hold(x):h('49899f'+d(x))
    def first(label):h('498d9f'+d(ENT));lab(label)
    def advance(label):
        h('4881c380000000 498d87'+d(END)+'4839c3');br('82',label)
    def setname():src(NAME);h('488d7b10 b908000000 f348a5')
    def clearrow():h('4889df 31c0 b910000000 f348ab')
    def byte(p,k):h('4180bf'+d(p)+'%02x'%k)
    lab('ops')
    eq(OP,34);br('84','list')
    eq(OP,43);br('84','grow')
    eq(OP,42);br('84','scrub')
    call('locate')
    for k,key in [(35,'create'),(36,'open'),(37,'edit'),(38,'resize'),(39,'rename'),(40,'delete'),(41,'copy')]:
        eq(OP,k);br('84',key)
    go('bad')
    lab('locate')
    clear(ROW,8);clear(FREE,8)
    val(NUM,0);first('find_loop')
    h('833b00');br('85','live')
    h('4983bf'+d(FREE)+'00');br('85','find_next')
    hold(FREE);load(NUM);save(INSERT);go('find_next')
    lab('live')
    h('807b1040');br('84','find_next')
    load(NUM);h('413b87'+d(IN+8));br('85','not_target')
    hold(ROW)
    lab('not_target');h('41ff87'+d(NUM))
    lab('find_next');advance('find_loop')
    eq(OP,35);br('84','located')
    h('4983bf'+d(ROW)+'00');br('84')
    lab('located');ok()

    lab('list')
    clear(OUT,480);cp(GEN,OUT,8);cp(QUOTA,OUT+16,8);cp(MASK,OUT+24,4)
    load(IN+8);h('3dff030000');br('87')
    save(OUT+8);h('83e805');br('83','window')
    h('31c0')
    lab('window');save(INDEX)
    val(NUM,0);first('next_item')
    h('833b00');br('84','skip_item')
    h('807b1040');br('84','skip_item')
    load(NUM);h('413b87'+d(IN+8));br('85','not_current')
    h('8b4308');save(OUT+32)
    lab('not_current')
    load(NUM);h('41ff87'+d(NUM)+'412b87'+d(INDEX)+'83f806');br('83','skip_item')
    h('6bc044');dst(OUT+64);h('4801c7 8b4308 ab 488d7310 b940000000 f3a4')
    lab('skip_item');advance('next_item')
    load(NUM);save(OUT+28)
    eq(IN+8,0);br('84','listed')
    h('413b87'+d(IN+8));br('86')
    lab('listed');phase(9);ok()

    lab('validate_name')
    load(IN+64);h('ffc8 83f83e');br('87','invalid')
    byte(NAME,0x40);br('84','invalid')
    byte(NAME,0x2e);br('84','invalid')
    src(NAME);h('418b8f'+d(IN+64))
    lab('char');h('ac 3c20');br('82','invalid')
    for code in ('2f','5c','7f'):
        h('3c'+code);br('84','invalid')
    h('ffc9');br('85','char')
    h('4889f7 b940000000 412b8f'+d(IN+64)+'31c0 f3aa')
    first('unique')
    h('833b00');br('84','unique_next')
    src(NAME);h('488d7b10 b908000000 f348a7');br('84','duplicate')
    lab('unique_next');advance('unique');ok()
    for k,value in [('invalid',-22),('duplicate',-17),('full',-28)]:
        lab(k);h('48c7c0'+d(value)+'c3')
    def validname():
        c('validate_name');h('85c0');br('85','return')
    lab('rename');validname();row();val(MOUNT,0);setname();go('commit')
    lab('delete');val(MOUNT,0);row();h('8b430c 412987'+d(USED));br('82')
    clearrow();val(IN+8,0);go('commit')
    lab('grow')
    load(IN+40);h('413b87'+d(QUOTA));br('86','invalid')
    h('3d'+d(i.capacity(n)));br('87','invalid')
    val(MOUNT,0);save(QUOTA);go('commit')

    lab('create');validname();clear(ROW,8);val(DESIRED,0);go('free_record')
    lab('copy');validname();row();h('8b4308');save(DESIRED)
    lab('free_record');h('498b9f'+d(FREE)+'4885db');br('84','full')
    hold(DST);load(INSERT);save(IN+8);go('allocate')
    lab('resize')
    load(IN+40);h('3d'+d(SIZE));br('87','invalid')
    save(DESIRED);go('reuse')
    lab('range')
    row();load(IN+12);h('a93f000000');br('85')
    h('3b4308');br('87')
    save(OFFSET);ok()
    lab('open');call('range')
    cp(GEN,OUT,8);cp(IN+8,OUT+8,8)
    row();h('8b4308');save(OUT+32)
    h('412b87'+d(OFFSET)+'b940000000 39c8 0f47c1');save(OUT+36)
    h('488d7310');dst(OUT+256);h('b908000000 f348a5')
    val(NEED,0);call('fetch')
    ok()
    lab('edit');call('range')
    load(IN+64);h('3d40000000');br('87','invalid')
    h('410387'+d(OFFSET)+'3d'+d(SIZE));br('87','invalid')
    # The last window changes EOF. Interior edits retain the suffix and
    # zero-fill any unused part of the 64-byte editable window.
    save(DESIRED);load(OFFSET);h('0540000000 3b4308');br('83','reuse')
    h('8b4308');save(DESIRED)
    lab('reuse');row();hold(DST)
    lab('allocate')
    load(DESIRED);h('83f801 83d000 05ff0f0000 c1e80c');save(NEED)
    h('4531c0')
    lab('candidate')
    h('4589c1 45038f'+d(NEED));br('82','full')
    h('453b8f'+d(QUOTA));br('87','full')
    first('exclude')
    h('833b00');br('84','disjoint')
    h('8b4304 4439c8');br('83','disjoint')
    h('03430c');br('82')
    h('4439c0');br('86','disjoint')
    h('4189c0');go('candidate')
    lab('disjoint');advance('exclude')
    h('458987'+d(START))
    phase(20);call('fetch')
    phase(21);val(MOUNT,0)
    h('498b9f'+d(DST)+'8b430c 412987'+d(USED));br('82')
    eq(OP,35);br('84','new_row')
    eq(OP,41);br('85','update')
    lab('new_row');clearrow();setname()
    lab('update');h('c70301000000')
    load(START);h('894304')
    load(DESIRED);h('894308')
    load(NEED);h('89430c 410187'+d(USED));br('82')
    src(HASH);h('488d7b50 b904000000 f348a5')
    lab('commit')
    h('49ff87'+d(GEN));br('84')
    cp(ROOT,M,32);cp(ROOT,CHAIN,32);digest(M,SLOT,CHAIN+32);digest(CHAIN,64,NEXT)
    call('slot');phase(22)
    transfer(2,(HEADER,),SLOT,M,True)
    phase(23);transfer(1,(HEADER,),SLOT,M,True)
    phase(24);call('root_check')
    lab('before_publish');call('extend')
    lab('published');phase(25);call('read');same(NEXT,NV+16,32)
    cp(NEXT,ROOT,32);val(MASK,3);val(MOUNT,1);go('list')
    lab('slot')
    load(GEN);h('ffc8 83e001 69c0'+d(STRIDE));save(HEADER);ok()
    lab('return');h('c3')

    # Whole-extent SHA-256 over the padded pages, identical on disk to R43-I.
    # Two independent streaming contexts cover source and candidate. Neither
    # requires a buffer proportional to the file length.
    from crypto import IV as initial
    lab('iv');a.raw.extend(struct.pack('<8I',*initial))
    lab('feed')
    src(BUF);h('b940000000')
    lab('feed_chunk')
    h('51 4889f2 4c89f1');r('e8','nc_sha_block')
    h('59 4883c640 ffc9');br('85','feed_chunk');h('c3')
    lab('finish_hash')
    # Input page count in EAX. Every page ends on a block boundary.
    h('48c1e00f 480fc8 50')
    clear(BLOCK,64);h('41c687'+d(BLOCK)+'80 58 498987'+d(BLOCK+56))
    h('498d97'+d(BLOCK)+'4c89f1');r('e8','nc_sha_block')
    h('b908000000 4c89f6 4c89f7')
    lab('swap');h('ad 0fc8 ab ffc9');br('85','swap');h('c3')
    READHASH=STATE+512
    def context(x):h('4d8db7'+d(x))
    lab('fetch')
    val(SRC,1);c('stream');h('85c0');br('84','return')
    eq(OP,35);br('84')
    # Only a source read or digest failure may trigger the other copy.
    eq(BAD,1);br('85')
    val(SRC,2);val(OUT+48,1);go('stream')
    lab('stream')
    val(BAD,0);val(OLD,0);val(PAGE,0)
    cp('iv',HASH,32);cp('iv',READHASH,32)
    row();h('4885db');br('84','step')
    h('8b4308 3d'+d(SIZE));br('87')
    h('83f801 83d000 05ff0f0000 c1e80c 3b430c');br('85')
    save(OLD);h('034304');br('82')
    h('413b87'+d(QUOTA));br('87')
    lab('step')
    load(PAGE);h('413b87'+d(OLD));br('83','source_end')
    row();h('034304 c1e003 05'+d(DATA));save(POS)
    val(BAD,1)
    eq(SRC,1);br('85','read_copy')
    transfer(1,(POS,),4096,BUF);go('page_in')
    lab('read_copy');transfer(2,(POS,),4096,BUF)
    lab('page_in')
    val(BAD,0);context(READHASH);c('feed')
    eq(OP,36);br('84','project')
    eq(OP,42);br('84','healing')
    go('candidate_page')
    lab('source_end')
    h('413b87'+d(NEED));br('83','stream_end')
    clear(BUF,4096)
    lab('candidate_page')
    load(PAGE);h('413b87'+d(NEED));br('83','more')
    eq(OP,37);br('85','padding')
    load(OFFSET);h('c1e80c 413b87'+d(PAGE));br('85','padding')
    load(OFFSET);h('25ff0f0000');dst(BUF);h('4801c7 57 31c0 b908000000 f348ab 5f')
    src(NAME);h('418b8f'+d(IN+64)+'f3a4')
    lab('padding')
    load(PAGE);h('ffc0 413b87'+d(NEED));br('85','write_page')
    h('c1e00c 412b87'+d(DESIRED)+'89c1');dst(BUF+4096);h('4829cf 31c0 f3aa')
    lab('write_page');context(HASH);c('feed')
    load(PAGE);h('410387'+d(START)+'c1e003 05'+d(DATA));save(POS)
    transfer(2,(POS,),4096,BUF,True)
    transfer(1,(POS,),4096,BUF,True)
    go('more')
    lab('project')
    load(OFFSET);h('c1e80c 413b87'+d(PAGE));br('85','more')
    load(OFFSET);h('25ff0f0000');src(BUF);h('4801c6');dst(OUT+64)
    h('418b8f'+d(OUT+36)+'f3a4');go('more')
    lab('healing')
    eq(HEALTH,0);br('84','more')
    eq(SRC,1);br('84','fix_copy')
    transfer(1,(POS,),4096,BUF,True);go('more')
    lab('fix_copy');transfer(2,(POS,),4096,BUF,True)
    lab('more');h('41ff87'+d(PAGE));go('step')
    lab('stream_end')
    eq(OLD,0);br('84','no_source')
    load(OLD);context(READHASH);c('finish_hash')
    val(BAD,1);row();src(READHASH)
    h('488d7b50 b904000000 f348a7');br('85')
    val(BAD,0)
    lab('no_source')
    eq(NEED,0);br('84','stream_ok')
    load(NEED);context(HASH);c('finish_hash')
    lab('stream_ok');ok()

    # Verify both replicas separately before any file repair. Only a known
    # good source can authorize a repair of the other namespace.
    lab('scrub')
    val(NEED,0);first('scrub_row')
    h('833b00');br('84','scrub_next')
    hold(ROW);val(HEALTH,0);val(SRC,1);c('stream');save(SCAN)
    val(SRC,2);c('stream');h('85c0');br('84','second_good')
    eq(SCAN,0);br('85')
    val(SRC,1);go('heal')
    lab('second_good');eq(SCAN,0);br('84','healthy')
    lab('heal');val(HEALTH,1);call('stream')
    lab('healthy');row()
    lab('scrub_next');advance('scrub_row')
    call('slot')
    for ns in (1,2):
        h('41f787'+d(MASK)+d(ns));br('85','present'+str(ns))
        transfer(ns,(HEADER,),SLOT,M,True)
        lab('present'+str(ns))
    val(MASK,3);go('list')
    lab('end')
    for k,v in expected(pair,n).items():lab(k);a.raw.extend(v)
    lab('limit')

@contextmanager
def resident(n,eui):
    from desktop43j import shell
    old=driver38.base
    original=board.emit
    image=native43d.image
    def base(*args,**kwargs):
        with shell(abi.w):return old(*args,**kwargs)
    class Admission(abi.z.g.Layer):
        def l(self,name):
            self.a.l(name)
            if name=='dev_find_nv':
                self.a.h('813e00580080');self.a.r('0f84','dev_next_nv')
    def build(mod,cfg,key,pair,locked=False):
        assert locked
        link=link42.emit
        def driver(a):
            link(a)
            emit(a.a,n,eui,pair)
        with patch.object(link42,'emit',driver),patch.object(driver38,'base',base),patch.object(board,'emit',lambda a:original(Admission(a))):
            img,l=image(mod,cfg,key,pair,True)
        assert l['j_dispatch']<l['j_end'] and len(img)<=abi.BANK-4096
        region=img[l['j_dispatch']-3072:l['j_limit']-3072]
        start=l['desktop_code']-3072
        desktop=img[start:start+abi.w.Loader.pages*4096]
        print('DESKTOP',start+3072,len(desktop),sha(desktop).hex(),flush=True)
        print('RESIDENT',n,len(img),len(region),sha(region).hex(),flush=True)
        return img,l
    from lab43i import lab
    with patch.object(lab.native,'image',build):yield
