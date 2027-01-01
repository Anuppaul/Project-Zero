"""PZFS growth service. Literal x86-64 instruction bytes, PE layout and fixups."""
from pathlib import Path
import sys,struct
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43h'))
import native43h as H
from native43h import g,prev,manager,d,sha

FIRST=112640
FILES=1024
SLOT=512+128*FILES
STRIDE=264
DATA=2*STRIDE
LIMIT=1<<20
MAIL=6144
INDEX=bytes.fromhex('01505a49')
NV={k:getattr(g,k).replace(g.INDEX,INDEX) for k in ('PUBLIC','READ','EXTEND','DEFINE')}
PUB=INDEX+g.PUB[4:]
NV['EXPECTED_PUBLIC']=g.EXPECTED_PUBLIC[:12]+PUB+bytes.fromhex('0022000b')+sha(PUB)
TYPE=bytes.fromhex('50465a49504f53448000000000004349')
OPS=('format','grow','put','get','delete','rename','list','scrub','save-home','restore-home','export-home','import-home')
HOME=b'@home'.ljust(64,b'\0')
P,R,Q,W=16,0xf00,0xf20,0xf40
DP,HD,T,PK,CMD,CPL=g.DP,g.CTRL,g.TPM,g.PACKET,g.CMD,g.CPL
# Private memory, disjoint from authenticated release, PZFS v1 and hash stack.
REQ=0x183000
OP,ARG,EXPECT,NAME,NEW=REQ+24,REQ+28,REQ+32,REQ+40,REQ+104
ROOT=0x184000
CHAIN=ROOT+32
NEXT=CHAIN+64
DIGEST=NEXT+32
EXT=ROOT+192
OFFSET,SIZE,ROW,FREE,FOUND,NEED,VALID,BASE,LOOP=range(0x185000,0x185048,8)
BUF,ALT=0x300000,0x200000
M=0x1a0000
GEN,QUOTA,USED,ENT,END=M+40,M+48,M+52,M+512,M+SLOT
assert END<ALT and SLOT<=STRIDE*512 and BUF+LIMIT==0x400000

def capacity(n):
    if not H.MIN<=n<=0xffffffff:raise ValueError('R43-I requires 131072..4294967295 sectors')
    return (n-33-FIRST-DATA)//8

def profile(pair,pin,primary,catalog,eui,n):
    maximum=capacity(n)
    p=H.policy(pair,pin,primary,catalog,eui,n)
    replica=g.ROOT+b'\x0c'+g.END
    box=g.ROOT+b'\x0e'+g.END
    grant=sha(b'PZFSI001'+p['spent']+replica+box+struct.pack('<III',FIRST,DATA,maximum))
    seed=g.media.make(b'x',True)
    return dict(target=p['target'],replica=replica,mail=box,home=g.ROOT+b'\x0f'+g.END,nvme=g.NVME,
                grant=grant,genesis=sha(bytes(32)+grant),spent=p['spent'],cat=g.CAT,catalog=catalog,
                role=(b'PZCOPY4I'+grant).ljust(512,b'\0'),request=b'PZREQ43I'+pair,
                identity=pair+struct.pack('<II',maximum,DATA),superblock=b'PZFSI001',
                user_type=TYPE+pair,user_label='PZFS User'.encode('utf-16le'),home_name=HOME,
                template_part_pmbr=seed[:512],template_part_front=seed[512:17408],
                template_part_rear=seed[-16896:],prefix=g.HEADER,trailer=g.TRAILER,ack=g.ACK,
                ticket=g.READ,pub=NV['PUBLIC'],expected=NV['EXPECTED_PUBLIC'],
                read=NV['READ'],extend=NV['EXTEND'])

class Service(H.Primary):
    def l(self,name):
        super().l(name)
        if name=='chosen':
            self.h('53 4883ec28')
            self.r('e8','i_service')
            self.h('4883c428 5b 4885c0')
            self.r('0f85','rescue_bad')

def emit(a,data,n,work):
    h,L,r=a.h,a.l,a.r
    def c(label):r('e8',label)
    def go(label):r('e9',label)
    def j(cc,label='i_bad'):r('0f'+cc,label)
    def check():h('4885c0');j('85')
    def call(label):c(label);check()
    def begin(label):L(label);h('4883ec38 fc')
    def ok():h('31c0 4883c438 c3')
    def msg(tag):
        data['say_'+tag]=b'PZ43I:'+tag.upper().encode()+b'\r\n\0'
        r('488d0d','say_'+tag);c('rel_receipt')
    def src(p):
        if isinstance(p,int):h('498db7'+d(p))
        else:r('488d35',p)
    def dst(p):
        if isinstance(p,int):h('498dbf'+d(p))
        else:r('488d3d',p)
    def count(size):h('b9'+d(size))
    def clear(p,size):dst(p);h('31c0');count(size//8);h('f348ab')
    def copy(p,q,size):src(p);dst(q);count(size);h('f3a4')
    def cmp(p,q,size):src(p);dst(q);count(size);h('f3a6')
    def match(p,q,size):cmp(p,q,size);j('85')
    def val(p,v):h('41c787'+d(p)+d(v))
    def load(p):h('418b87'+d(p))
    def save(p):h('418987'+d(p))
    def equal(p,v):h('4181bf'+d(p)+d(v))
    def hashbuf(at,length,out):
        h('498d8f'+d(at))
        h('ba'+d(length) if length is not None else '418b97'+d(SIZE))
        h('4d8d87'+d(out));call('n_sha256')
    def locate(path,guid,consumed):
        r('488d05',path);h('498987'+d(DP))
        r('488d0d',guid);h('498d97'+d(DP)+'4d8d87'+d(HD)+'41ff96b8000000');check()
        r('488d05',path);h('4883c0%02x 493b87'%consumed+d(DP));j('85')
    def handle(guid,at):
        h('498b8f'+d(HD));r('488d15',guid)
        h('4d8d87'+d(at)+'41ff9698000000');check()
        h('4983bf'+d(at)+'00');j('84')
    def io(dev,at,size,buf,write=False,soft=False):
        h('41ba'+d(dev))
        h('41b8'+d(at) if at is not None else '458b87'+d(OFFSET)+'4181c0'+d(FIRST if dev==P else 8))
        h('41b9'+d(size) if size is not None else '458b8f'+d(SIZE))
        h('498d87'+d(buf))
        c('i_write' if write else 'i_read')
        if not soft:check()
    def tpm(key):
        clear(T,512)
        h('498b8f00080000')
        if key=='packet':h('ba41000000 4d8d87'+d(EXT))
        else:h('ba'+d(len(data[key])));r('4c8d05',key)
        h('41b900020000 498d87'+d(T)+'4889442420 ff5118');check()
    def readnv(key):
        tpm(key);match(T,'prefix',16);match(T+48,'trailer',5)
    def trust():
        call('same_nv')
        readnv('ticket');match(T+16,'spent',32)
        readnv('cat');match(T+16,'catalog',32)
        tpm('pub');match(T,'expected',62)
        readnv('read')
    begin('i_service')
    h('49837f6000');j('85')
    trust();copy(T+16,ROOT,32);msg('authorized')
    call('i_devices');msg('devices')
    io(R,0,512,ALT);match(ALT,'role',512)
    io(Q,0,512,REQ);match(REQ,'request',24)
    call('i_layout');msg('layout')
    call('i_command');msg('done')
    equal(OP,9);j('83','rel_halt')
    ok()
    L('i_bad');L('g_fail');h('b801000000 4883c438 c3')
    begin('i_devices')
    h('4983beb800000000');j('84')
    for path,dev,sectors in [('target',P,n),('replica',R,n-33-FIRST+8),('mail',Q,MAIL),('home',W,work)]:
        if dev==W:
            ok()
            begin('i_home_device')
        locate(path,'rel_block_guid',len(data[path])-4)
        handle('rel_block_guid',g.TEMP)
        h('498b87'+d(g.TEMP)+'4c8b5008 4d85d2');j('84')
        h('418b12')
        if dev==P:
            h('493b4710');j('85')
            h('4d3b5720');j('85')
            h('413b5718');j('85')
        else:h('498987'+d(dev)+'418997'+d(dev+8)+'4d8997'+d(dev+16))
        h('41817a18'+d(sectors-1));j('85')
        h('41837a1c00');j('85')
        h('418b4210 3d00020000');j('87')
        h('448d48ff 4485c8');j('85')
        for off in ('18','20','28'):
            h('498b87'+d(dev)+'488378'+off+'00');j('84')
    ok()

    # R10D selects one immutable block tuple. R8D=LBA, R9D=bytes, RAX=buffer.
    L('i_read');h('41bb18000000');go('i_transfer')
    L('i_send');h('41bb20000000')
    begin('i_transfer')
    h('4889442420 4d01fa 4c89d2 498b0a 4c8b5108 4c3b5210')
    # RDX holds the captured tuple until its media pointer and ID match.
    # The device-specific read and write sequences never use LBAs from GPT.
    j('85');h('8b5208 413b12');j('85')
    h('41807a0501');j('85')
    h('6641837a0600');j('85')
    h('41817a0c00020000');j('85')
    h('4c89c8 48ffc8 483d'+d(LIMIT-1));j('87')
    h('41f7c1ff010000');j('85')
    h('48c1e809 4c01c0 493b4218');j('87')
    h('418b12 42ff1419 4883c438 c3')
    begin('i_write')
    h('4d8987000e0000 4d898f080e0000 4d8997100e0000 498987180e0000')
    call('i_send')
    equal(0xe10,P);j('85','i_other_flush')
    call('rel_flush');call('i_barrier');go('i_check_write')
    L('i_other_flush');h('458b97100e0000 4b8b0c17 ff5128');check()
    L('i_check_write')
    h('4d8b87000e0000 4d8b8f080e0000 4d8b97100e0000 498d87'+d(ALT))
    call('i_read')
    h('498bb7180e0000 418b8f080e0000');dst(ALT);h('f3a6');j('85')
    ok()
    begin('i_barrier')
    locate('target','nvme',18);handle('nvme',g.PASS)
    clear(PK,256)
    val(PK,80000000);val(PK+36,1);val(CMD+8,1)
    for p,k in [(CMD,40),(CPL,48)]:h('498d87'+d(p)+'498987'+d(PK+k))
    h('498b8f'+d(g.PASS)+'4883790800');j('84')
    h('ba01000000 4d8d87'+d(PK)+'4531c9 ff5108');check()
    h('6641f787'+d(CPL+14)+'feff');j('85')
    ok()
    # Construct the original profile through the R43-H native planner. Patch
    # only entry 3, then recompute the two table and header CRCs in the guest.
    begin('i_layout')
    h('498b4720 488b4818');r('488b15','h_last');call('h_plan')
    io(P,0,512,ALT);match(ALT,H.PMBR,512)
    for buf,lba in [(H.BACK,n-33),(H.FRONT,1)]:
        old=0x1e2000
        copy(buf,old,16896)
        head=buf+(16384 if lba!=1 else 0)
        table=buf+(512 if lba==1 else 0)
        entry=table+256
        copy('user_type',entry,32);val(entry+32,FIRST)
        copy(head+48,entry+40,8);copy('user_label',entry+56,18)
        src(table);count(16384);c('h_crc');save(head+88)
        val(head+16,0);src(head);count(92);c('h_crc');save(head+16)
        io(P,lba,16896,ALT)
        tag=str(buf)
        cmp(ALT,buf,16896);j('84','layout_next'+tag)
        match(ROOT,'genesis',32);equal(OP,1);j('85')
        # For an interrupted conversion each affected sector may still have
        # either known value. Never import an arbitrary partition table.
        for delta,length in ((0,512),(512,512),(1024,15872)) if lba==1 else ((0,512),(512,15872),(16384,512)):
            key=tag+'_'+str(delta)
            cmp(ALT+delta,old+delta,length);j('84','layout_ok'+key)
            match(ALT+delta,buf+delta,length)
            L('layout_ok'+key)
        L('layout_next'+tag)
    ok()

    begin('i_command')
    cmp(ROOT,'genesis',32);j('85','i_mount')
    equal(OP,1);j('85')
    h('4983bf'+d(EXPECT)+'00');j('85')
    clear(M,SLOT);copy('superblock',M+32,8);copy('identity',M+56,24)
    val(QUOTA,16);copy(ROOT,M,32);val(GEN,1)
    # Allow an exact unpublished initial root after an interrupted format.
    # No data or unrelated nonzero bytes may be adopted by this operation.
    for dev,start in [(P,FIRST),(R,8)]:
        tag=str(dev)
        io(dev,start,SLOT,ALT);cmp(ALT,M,SLOT);j('84','i_empty'+tag)
        dst(ALT);count(SLOT//8);h('31c0 f348af');j('85')
        L('i_empty'+tag)
        val(LOOP,start+SLOT//512)
        stop=start+n-33-FIRST
        L('i_zeros'+tag)
        h('b8'+d(stop)+'412b87'+d(LOOP));j('84','i_zero_end'+tag)
        h('b900080000 39c8 0f42c8 41018f'+d(LOOP))
        h('458b87'+d(LOOP)+'4129c8 4189c9 41c1e109 41ba'+d(dev)+'498d87'+d(ALT))
        h('41898f'+d(SIZE));call('i_read')
        dst(ALT);h('418b8f'+d(SIZE)+'c1e106 31c0 f348af');j('85')
        go('i_zeros'+tag)
        L('i_zero_end'+tag)
    msg('blank')
    io(P,n-33,16896,H.BACK,True);msg('rear')
    io(P,1,16896,H.FRONT,True);msg('front')
    go('i_publish')

    L('i_mount')
    val(VALID,0)
    for dev,start in [(P,FIRST),(R,8)]:
        for slot in (0,1):
            label='i_skip'+str(dev)+'_'+str(slot)
            io(dev,start+slot*STRIDE,SLOT,ALT,soft=True)
            h('4885c0');j('85',label)
            copy(ALT,CHAIN,32);hashbuf(ALT,SLOT,CHAIN+32);hashbuf(CHAIN,64,NEXT)
            cmp(ROOT,NEXT,32);j('85',label)
            load(ALT+40);h('ffc8 83e001 83f8%02x'%slot);j('85')
            match(ALT+32,'superblock',8);match(ALT+56,'identity',24)
            copy(ALT,M,SLOT);h('41838f'+d(VALID)+('01' if dev==P else '02'))
            L(label)
    equal(VALID,0);j('84')
    h('498b87'+d(GEN)+'493b87'+d(EXPECT));j('85')
    load(QUOTA);h('3d'+d(capacity(n)));j('87')
    h('413b87'+d(USED));j('82')
    msg('mounted')
    call('i_ops');ok()

    L('i_commit')
    h('49ff87'+d(GEN));j('84')
    copy(ROOT,M,32)
    L('i_publish')
    call('i_slot')
    hashbuf(M,SLOT,CHAIN+32);copy(ROOT,CHAIN,32);hashbuf(CHAIN,64,NEXT)
    io(R,None,SLOT,M,True);msg('replicated')
    io(P,None,SLOT,M,True);msg('staged')
    trust();match(T+16,ROOT,32)
    copy('extend',EXT,len(NV['EXTEND']));copy(CHAIN+32,EXT+len(NV['EXTEND']),32)
    L('i_before_extend')
    tpm('packet');match(T,'ack',19)
    L('i_after_extend')
    readnv('read');match(T+16,NEXT,32);msg('committed')
    ok()
    begin('i_slot')
    load(GEN);h('ffc8 83e001 69c0'+d(STRIDE));save(OFFSET)
    ok()
    # A request is serialized by the firmware, with the expected generation
    # already compared against the single TPM-authorized snapshot.
    def row():h('498b9f'+d(ROW))
    def remember():h('49899f'+d(ROW))
    def slotloop(label):
        h('498d9f'+d(ENT))
        L(label)
    def advance(label):
        h('4881c380000000 498d87'+d(END)+'4839c3');j('82',label)
    def lookup(name):
        h('498d87'+d(name)+'498987'+d(BASE));call('i_find')
        h('498b9f'+d(FOUND)+'4885db')
    def erase():h('4889df 31c0 b910000000 f348ab')
    def store_name(p):src(p);h('488d7b10 b908000000 f348a5')
    begin('i_ops')
    for k,label in [(2,'grow'),(7,'list'),(8,'scrub'),(9,'home'),(10,'home'),(11,'home'),(12,'home')]:
        equal(OP,k);j('84','i_'+label)
    # Both components in a rename are subject to the same canonical form.
    for pos in (NAME,NEW):
        if pos==NEW:equal(OP,6);j('85','i_lookup')
        src(pos);call('i_component')
    L('i_lookup')
    lookup(NAME);remember()
    equal(OP,3);j('84','i_put')
    h('4885db');j('84')
    for k,label in [(4,'get'),(5,'delete'),(6,'rename')]:
        equal(OP,k);j('84','i_'+label)
    go('i_bad')
    L('i_list')
    io(Q,4096,SLOT,M,True);msg('list');ok()
    L('i_grow')
    load(ARG);h('413b87'+d(QUOTA));j('86')
    h('413b87'+d(M+72));j('87')
    save(QUOTA);msg('grow');go('i_commit')
    L('i_delete')
    h('8b430c 412987'+d(USED));j('82')
    erase();msg('delete');go('i_commit')
    L('i_rename')
    lookup(NEW);j('85')
    row();store_name(NEW);msg('rename');go('i_commit')
    L('i_get')
    call('i_fetch')
    io(Q,4096,None,BUF,True)
    row();clear(0x186000,512);h('4889de');dst(0x186000);count(2);h('f348a5')
    io(Q,4095,512,0x186000,True);msg('get');ok()
    L('i_put')
    load(ARG);h('3d'+d(LIMIT));j('87')
    call('i_reserve')
    # Caller supplies exact length. Always zero-fill every final page byte
    # so that content beyond EOF cannot be read through a subsequent get.
    io(Q,8,None,BUF)
    load(ARG);dst(BUF);h('4801c7 418b8f'+d(SIZE)+'29c1 31c0 f3aa')
    L('i_store')
    hashbuf(BUF,None,DIGEST)
    io(R,None,None,BUF,True);msg('data_copy')
    io(P,None,None,BUF,True);msg('data')
    row()
    h('8b430c 412987'+d(USED));j('82')
    erase();h('c70301000000')
    load(LOOP);h('894304')
    load(ARG);h('894308')
    load(NEED);h('89430c 410187'+d(USED));j('82')
    store_name(NAME);src(DIGEST);h('488d7b50 b904000000 f348a5')
    go('i_commit')

    begin('i_component')
    h('803e00');j('84')
    h('803e40');j('84')
    h('803e2e');j('84')
    count(64)
    L('i_letter')
    h('ac 84c0');j('84','i_tail')
    h('3c20');j('82')
    for byte in ('2f','5c','7f'):
        h('3c'+byte);j('84')
    h('ffc9');j('85','i_letter')
    go('i_bad')
    L('i_tail')
    h('4889f7 ffc9 31c0 f3ae');j('85')
    ok()

    begin('i_find')
    h('49c787'+d(FOUND)+d(0)+'49c787'+d(FREE)+d(0))
    slotloop('i_find_row')
    h('833b00');j('85','i_live')
    h('4983bf'+d(FREE)+'00');j('85','i_find_next')
    h('49899f'+d(FREE));go('i_find_next')
    L('i_live')
    h('498bb7'+d(BASE)+'488d7b10 b908000000 f348a7');j('85','i_find_next')
    h('49899f'+d(FOUND))
    ok()
    L('i_find_next');advance('i_find_row')
    ok()

    # Copy on write. The old extent also excludes space during replacement.
    # Each restart advances strictly past an intersecting live extent.
    begin('i_reserve')
    row();h('4885db');j('85','i_existing')
    h('498b9f'+d(FREE)+'4885db');j('84')
    remember()
    L('i_existing')
    load(ARG);h('83f801 83d000 05ff0f0000 c1e80c');save(NEED)
    h('c1e00c');save(SIZE)
    h('4531c0')
    L('i_candidate')
    h('4589c1 45038f'+d(NEED));j('82')
    h('453b8f'+d(QUOTA));j('87')
    slotloop('i_exclude')
    h('833b00');j('84','i_disjoint')
    h('8b4304 4439c8');j('83','i_disjoint')
    h('03430c');j('82')
    h('4439c0');j('86','i_disjoint')
    h('4189c0');go('i_candidate')
    L('i_disjoint')
    advance('i_exclude')
    h('4489c0');save(LOOP)
    h('c1e003 05'+d(DATA));save(OFFSET)
    ok()

    # Compare both copies with the authenticated content hash. Only scrub
    # writes repairs. A normal read can survive one bad or unreadable copy.
    begin('i_fetch')
    row()
    h('8b430c ffc8 3dff000000');j('87')
    h('ffc0 89c1 c1e00c 394308');j('87')
    save(SIZE);h('8b4304 01c1');j('82')
    h('413b8f'+d(QUOTA));j('87')
    h('c1e003 05'+d(DATA));save(OFFSET)
    GOOD=0x185050
    val(GOOD,0)
    for dev,buf,bit in [(P,BUF,1),(R,ALT,2)]:
        skip='i_miss'+str(dev)
        io(dev,None,None,buf,soft=True);h('4885c0');j('85',skip)
        hashbuf(buf,None,DIGEST);row();src(DIGEST)
        h('488d7b50 b904000000 f348a7');j('85',skip)
        h('41838f'+d(GOOD)+'%02x'%bit)
        L(skip)
    equal(GOOD,0);j('84')
    equal(GOOD,3);j('84','i_clean')
    equal(GOOD,2);j('85','i_fix_copy')
    src(ALT);dst(BUF);h('418b8f'+d(SIZE)+'f3a4');msg('fallback')
    equal(OP,8);j('85','i_clean')
    io(P,None,None,BUF,True);msg('healed_data');go('i_clean')
    L('i_fix_copy')
    equal(OP,8);j('85','i_clean')
    io(R,None,None,BUF,True);msg('healed_copy')
    L('i_clean');ok()
    L('i_scrub')
    slotloop('i_check_file')
    h('833b00');j('84','i_next_file')
    remember();call('i_fetch');row()
    L('i_next_file');advance('i_check_file')
    call('i_slot')
    for dev,bit,tag in [(P,1,'primary'),(R,2,'mirror')]:
        h('41f787'+d(VALID)+d(bit));j('85','i_current_'+tag)
        io(dev,None,SLOT,M,True);msg('healed_'+tag)
        L('i_current_'+tag)
    msg('scrub');ok()
    # Desktop transfer uses PZFS v1's real slot scanner and namespace validator.
    # The work disk is attached exclusively at the maintenance port. Its bytes
    # outside the two mutable slots must still match the signed installation.
    L('i_home')
    call('i_home_device')
    cache=0x190000
    newest=0x185058
    msg('desktop')
    for i in range(8):
        io(W,i*2048,LIMIT,ALT)
        if i==0:
            copy(ALT+8192,cache,22*512)
            for base in (16,32):clear(ALT+base*512,3072)
        hashbuf(ALT,LIMIT,DIGEST);match(DIGEST,'work_'+str(i),32)
    equal(OP,11);j('83','i_transfer_file')
    copy('home_name',NAME,64);lookup(NAME);remember()
    L('i_transfer_file')
    clear(BUF,4096);clear(newest,8)
    for slot in range(2):
        nxt='i_older'+str(slot)
        count(slot);c('fs_scan_slot')
        h('4883f801');j('85',nxt)
        start=cache+slot*8192
        match(start+512+768,'apps',512)
        h('498b87'+d(start+8)+'493b87'+d(newest));j('86',nxt)
        h('498987'+d(newest))
        copy(start,BUF,3072)
        L(nxt)
    equal(OP,10);j('84','i_restore')
    h('4983bf'+d(newest)+'00');j('84')
    equal(OP,11);j('82','i_snapshot')
    # Owner names the desktop record, its generation and an expanded filename.
    # Only live user files are eligible. Keep the two system records immutable.
    h('498b87'+d(newest)+'493b87'+d(REQ+168));j('85')
    src(NAME);call('i_component');lookup(NAME);remember()
    load(ARG);h('83e804 83f804');j('87')
    h('c1e008 0500050000');save(LOOP)
    copy(BUF+512,0x19d000,2560)
    load(LOOP);src(0x19d000);h('4801c6 48833e02');j('85')
    h('488b4e18 4883c640')
    equal(OP,12);j('84','i_import')
    h('41898f'+d(ARG)+'4989f3')
    clear(BUF,4096);dst(BUF)
    h('4c89de 418b8f'+d(ARG)+'f3a4')
    call('i_reserve');msg('export_home');go('i_store')
    L('i_import')
    row();h('4885db');j('84')
    h('817b08c0000000');j('87')
    clear(0x19c000,4096)
    val(0x19c008,1);copy(newest,0x19c010,8);copy(BUF+40,0x19c018,8)
    call('i_fetch')
    call('fs_begin')
    load(LOOP);dst(0x19e000);h('4801c7')
    row();h('8b4b08 48894f18 4883c740')
    src(BUF);count(192);h('f3a4')
    call('fs_commit');msg('import_home');ok()
    L('i_snapshot')
    row();h('4885db');j('84','i_snapshot_new')
    # A stale desktop fallback may not replace a newer backup.
    copy(BUF,0x187000,4096);call('i_fetch')
    h('498b87'+d(BUF+8)+'493b87'+d(newest));j('83')
    copy(0x187000,BUF,4096)
    L('i_snapshot_new')
    val(ARG,3072);call('i_reserve')
    msg('save_home');go('i_store')
    L('i_restore')
    row();h('4885db');j('84')
    h('817b08000c0000');j('85')
    call('i_fetch')
    match(BUF+512+768,'apps',512)
    h('498b87'+d(BUF+8)+'493b87'+d(newest));j('82')
    j('87','i_restore_new')
    # Refuse a fork at the same desktop generation. Identical replay is a no-op.
    h('41f787'+d(BUF+40)+d(1));j('85','i_same_second')
    match(BUF,cache,3072);go('i_home_done')
    L('i_same_second');match(BUF,cache+8192,3072);go('i_home_done')
    L('i_restore_new')
    clear(0x186000,512)
    equal(BUF+40,1);j('84','i_second')
    equal(BUF+40,0);j('85')
    for slot in range(2):
        if slot:L('i_second')
        start=16+slot*16
        copy(BUF,cache+slot*8192,3072)
        count(slot);c('fs_scan_slot');h('4883f801');j('85')
        io(W,start,512,0x186000,True)
        io(W,start+1,2560,BUF+512,True)
        io(W,start,512,BUF,True)
        io(W,start,3072,ALT);match(ALT,BUF,3072)
        go('i_home_done')
    L('i_home_done');msg('restore_home');ok()
    # PZFS scanner input RAX = work LBA. Only the prefetched window is visible.
    L('blk_read')
    h('4883e810 4883f815');j('87','i_bad_sector')
    src(cache);h('48c1e009 4801c6');dst(0x196000);count(64);h('f348a5 31c0 c3')
    L('i_bad_sector');h('48c7c0fbffffff c3')
    begin('blk_write')
    h('4883f810');j('82')
    h('4883f815');j('86','i_work_write')
    h('4883f820');j('82')
    h('4883f825');j('87')
    L('i_work_write')
    h('4189c0 41ba'+d(W)+'41b900020000 498d87'+d(0x196000))
    call('i_write');ok()
    begin('blk_flush')
    h('498b8f'+d(W)+'ff5128');check()
    ok()
    import transaction,namespace
    def region(module,start,stop):
        section=manager.Bytes()
        module.emit(section)
        off,end=section.labels[start]-manager.TEXT,section.labels[stop]-manager.TEXT if stop else len(section.raw)
        pos=len(a.raw)
        a.raw.extend(section.raw[off:end])
        for label,address in section.labels.items():
            if off<=address-manager.TEXT<end:
                assert label not in a.labels
                a.labels[label]=address+pos-off
        a.fix.extend((at+pos-off,label) for at,label in section.fix if off<=at<end)
    region(transaction,'fs_hash','fs_mount')
    region(transaction,'fs_scan_slot',None)
    region(namespace,'ns_name_valid','ns_find')
    H.plan(a)
    L('i_end')

def selector(pair,pin,primary,catalog,eui,n,work):
    if not __debug__:raise RuntimeError('enable link checks')
    payload=profile(pair,pin,primary,catalog,eui,n)
    assert len(work)==8*LIMIT and work[8192:8200]==b'PZFSC001'
    payload['apps']=work[17*512+768:17*512+1280]
    fixed=bytearray(work)
    for start in (16,32):fixed[start*512:(start+6)*512]=bytes(3072)
    for i in range(8):payload['work_'+str(i)]=sha(fixed[i*LIMIT:(i+1)*LIMIT])
    def finish(a,ro):
        emit(a,payload,n,len(work)//512)
        base=manager.align(manager.TEXT+len(a.raw),4096)
        data=bytearray(ro.ljust(512,b'\0'))
        for key,b in payload.items():
            assert key not in a.labels
            a.labels[key]=base+len(data)
            data.extend(b)
            data.extend(bytes(-len(data)%16))
        return H.old_pack(a,bytes(data),state_bytes=0x400000)
    with H.geometry(n),patch.object(prev,'Scan',Service),patch.object(manager,'pack',finish):
        return prev.selector(pair,pin)
