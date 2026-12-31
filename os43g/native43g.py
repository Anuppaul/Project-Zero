"""Signed R43-G maintenance medium. All guest instructions are literal x86-64."""
from pathlib import Path
from unittest.mock import patch
import hashlib,struct,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43f'))
import native43f as f
from native43e import previous as prev,manager,media,d,layout
abi=prev.abi
S=512
# Reuse R43's controller tuple, authenticated bank and SHA scratch.
BANK=0x2000
BUF=0x190000
LIMIT=0x350000
TH,AH,TEMP,PATH,PHASE,MODE,TAIL=0xe00,0xe08,0xe10,0xe18,0xe20,0xe24,0xe28
CTRL,DP,PASS=0xe30,0xe38,0xe40
CLAIM=0x1000
TPM=0x1200
PACKET=0x1400
CMD=0x1480
CPL=0x14c0
DEVICE=bytes.fromhex('916e57093f6dd2118e3900a0c969723b')
NVME=bytes.fromhex('1283c752dc8e334298f21a1aa5e388a5')
ROOT=bytes.fromhex('02010c00d041030a000000000101060000')
END=bytes.fromhex('7fff0400')
ARCHIVE=ROOT+b'\x0c'+END
INDEX=bytes.fromhex('01505a47')
READ=abi.READ.replace(bytes.fromhex('01505a42'),INDEX)
CAT=abi.READ.replace(bytes.fromhex('01505a42'),bytes.fromhex('01505a35'))
EXTEND=abi.EXTEND.replace(bytes.fromhex('01505a42'),INDEX)
PUBLIC=bytes.fromhex('80010000000e00000169')+INDEX
DEFINE=bytes.fromhex('80020000002d0000012a40000001000000094000000900000000000000000e')+INDEX+bytes.fromhex('000b0202004200000020')
HEADER=bytes.fromhex('80020000003500000000000000220020')
TRAILER=bytes.fromhex('0000010000')
ACK=bytes.fromhex('8002000000130000000000000000')+TRAILER
def sha(data):return hashlib.sha256(data).digest()
PUB=INDEX+bytes.fromhex('000b2202004200000020')
EXPECTED_PUBLIC=bytes.fromhex('80010000003e00000000000e')+PUB+bytes.fromhex('0022000b')+sha(PUB)
PLAN=(('bank',100016,3072),('files',3588,24),('fat2',2834,1),('fat1',2080,1),
      ('backup',2054,2),('volume',2048,2),('rear',131039,33),('front',1,33),('pmbr',0,1))
MARKER=100000

def policy(pair,pin,primary,catalog,eui):
    if (len(pair)!=16 or not any(pair) or len(pin)!=32 or len(catalog)!=32 or
            not 0<eui<2**64-1):raise ValueError('invalid replacement profile')
    target=ROOT+bytes.fromhex('0b0317100001000000')+eui.to_bytes(8,'big')+END
    identity=b'PZ43G001'+pair+pin+sha(primary)+catalog+target+ARCHIVE+struct.pack('<II',512,media.N)
    grant=sha(identity)
    bind=sha(b'PZ43G-BIND'+grant)
    seal=sha(b'PZ43G-SEAL'+grant)
    ready=sha(bytes(32)+grant)
    bound=sha(ready+bind)
    spent=sha(bound+seal)
    return dict(target=target,archive=ARCHIVE,grant=grant,ready=ready,bound=bound,spent=spent,
                bind=EXTEND+bind,seal=EXTEND+seal,pending=(b'PZSTAG43'+grant+identity).ljust(S,b'\0'),
                catalog=catalog,read=READ,cat=CAT,public=PUBLIC,expected_public=EXPECTED_PUBLIC,
                prefix=HEADER,trailer=TRAILER,ack=ACK,device=DEVICE,nvme=NVME)

def gaps():
    cursor=0
    for _,at,n in sorted(PLAN+(('claim',MARKER,1),),key=lambda x:x[1]):
        assert cursor<=at
        if at>cursor:yield cursor,at-cursor
        cursor=at+n
    assert cursor==media.N

class Link(prev.Scan):
    # Substitute the fixed scan and archive-only engine. Preserve Secure Boot,
    # TCG2, record authentication, LoadImage and resident handoff verbatim.
    def truncate(self,label):
        pos=self.labels[label]
        del self.raw[pos-manager.TEXT:]
        self.fix[:]=[(i,s) for i,s in self.fix if i+manager.TEXT<pos]
        for name,address in list(self.labels.items()):
            if address>pos:del self.labels[name]
    def h(self,s):
        if s=='4889c1 418b12 41b8'+d(MARKER)+' 41b900020000':self.l('g_scan_link')
        if s=='31db 49c787400d000000000000':self.l('g_engine_link')
        # Read-only archive, writable target. No logical partitions.
        if s=='6641837a0600' and 'rel_scan_next' not in self.labels:s='41807a0600'
        super().h(s)
    def l(self,name):
        if name=='rel_scan_next':
            self.truncate('g_scan_link')
            self.r('e8','check_rescue');self.h('4885c0');self.r('0f85','rel_scan_bad')
        if name=='release_flush':self.truncate('release_read')
        if name=='copy_marker':
            self.truncate('check_rescue')
            self.r('e9','g_scan')
        if name=='chosen':
            self.truncate('g_engine_link')
            self.h('31db');self.r('e8','g_replace');self.h('4885c0');self.r('0f85','rescue_bad')
        if name=='rescue_bad':self.truncate('next_bank')
        super().l(name)

def emit(a,data):
    h,L,r=a.h,a.l,a.r
    def call(n):r('e8',n)
    def go(n):r('e9',n)
    def j(cc,n='g_fail'):r('0f'+cc,n)
    def check():h('4885c0');j('85')
    def checked(n):call(n);check()
    def begin(n):L(n);h('4883ec38 fc')
    def ok():h('31c0 4883c438 c3')
    def msg(n):r('488d0d','g_msg_'+n);call('rel_receipt')
    def src(n):
        if isinstance(n,int):h('498db7'+d(n))
        else:r('488d35',n)
    def dst(n):
        if isinstance(n,int):h('498dbf'+d(n))
        else:r('488d3d',n)
    def count(n):h('b9'+d(n))
    def clear(p,n):dst(p);h('31c0');count(n//8);h('f348ab')
    def compare(p,q,n):
        src(p);dst(q)
        if n%8:count(n);h('f3a6')
        else:count(n//8);h('f348a7')
    def match(p,q,n):compare(p,q,n);j('85')
    def setval(p,n):h('41c787'+d(p)+d(n))
    def state(p,n):h('4183bf'+d(p)+f'{n:02x}')
    def handle(off,label,out):
        h('498b8f'+d(off));r('488d15',label)
        h('4d8d87'+d(out)+' 41ff9698000000');check()
        h('4983bf'+d(out)+'00');j('84')
    def path(label):
        h('498bb7'+d(PATH));dst(label);count(len(data[label]));h('f3a6')
    begin('g_scan')
    h('498b4708 488b0cd8 49898f'+d(TEMP))
    handle(TEMP,'device',PATH)
    path('target');j('85','g_other')
    h('498b4730 4c8b5008 41807a0700');j('85')
    h('498b8f'+d(TEMP)+' 49898f'+d(TH))
    h('49ff4728 49894710 4d895720 418b12 41895718')
    ok()
    L('g_other')
    path('archive');j('85','g_unrelated')
    h('498b4730 4c8b5008 41807a0701');j('85')
    h('498b8f'+d(TEMP)+' 49898f'+d(AH))
    h('49ff4760 49894768 4d895778 418b12 41895770')
    ok()
    L('g_unrelated')
    h('498b4730 488b4008 80780701');j('85')
    ok()
    for label,off,slot in [('target',TH,16),('archive',AH,104)]:
        begin('g_'+label)
        handle(off,'device',PATH);path(label);j('85')
        handle(off,'rel_block_guid',TEMP)
        h('498b8f'+d(TEMP)+'493b4f'+f'{slot:02x}');j('85')
        h('4c8b5108 4d3b57'+f'{slot+16:02x}');j('85')
        h('418b12 413b57'+f'{slot+8:02x}');j('85')
        h('41807a0501');j('85')
        h('6641837a0600' if label=='target' else '6641817a060001')
        j('85')
        h('41817a0c00020000');j('85')
        h('49817a18'+d(media.N-1));j('85')
        h('418b4210 83f810');j('87')
        h('448d48ff 4485c8');j('85')
        ok()

    def request(lba,n):h('41b8'+d(lba)+'41b9'+d(n))
    def io_head(archive=False):
        h('498b4f68 418b5770' if archive else '498b4f10 418b5718')
    def read(at,n):request(at,n);checked('g_read')
    begin('g_read')
    h('4c89442428 4c894c2430')
    checked('g_target')
    io_head()
    h('4c8b442428 4c8b4c2430 498d87'+d(BUF)+'4889442420 ff5118');check()
    ok()
    begin('g_source')
    checked('g_archive')
    io_head(True);request(MARKER,512)
    h('498d8700020000 4889442420 ff5118');check()
    match(512,'copy_marker',512)
    ok()
    begin('g_load')
    checked('g_source')
    io_head(True);request(abi.LBA,abi.BANK)
    h('498d87'+d(BANK)+'4889442420 ff5118');check()
    checked('record')
    ok()

    # Explicit NVMe namespace flush through the controller resolved from the
    # signed device path. BlockIO alone may leave a volatile device cache.
    begin('g_barrier')
    checked('g_target')
    checked('rel_flush')
    h('4983beb800000000');j('84')
    r('488d05','target');h('498987'+d(DP))
    r('488d0d','nvme');h('498d97'+d(DP)+'4d8d87'+d(CTRL)+'41ff96b8000000');check()
    r('488d05','target');h('4883c012 493b87'+d(DP));j('85')
    handle(CTRL,'nvme',PASS)
    clear(PACKET,256)
    setval(PACKET,80000000);setval(PACKET+36,1);setval(CMD+8,1)
    for p,k in [(CMD,40),(CPL,48)]:
        h('498d87'+d(p)+'498987'+d(PACKET+k))
    h('498b8f'+d(PASS)+'4883790800');j('84')
    h('ba01000000 4d8d87'+d(PACKET)+'4531c9 ff5108');check()
    h('6641f787'+d(CPL+14)+'feff');j('85')
    ok()

    def tpm(n):
        clear(TPM,512)
        h('498b8f00080000 ba'+d(len(data[n])));r('4c8d05',n)
        h('41b900020000 498d87'+d(TPM)+'4889442420 ff5118');check()
    def readnv(n):
        tpm(n);match(TPM,'prefix',16);match(TPM+48,'trailer',5)
    begin('g_ticket')
    tpm('public');match(TPM,'expected_public',62)
    readnv('read')
    for i,name in enumerate(['ready','bound','spent'],1):
        compare(TPM+16,name,32);j('85','g_next_'+name)
        h('b8'+d(i)+'4883c438 c3')
        L('g_next_'+name)
    ok()
    begin('g_auth')
    checked('same_nv')
    readnv('cat');match(TPM+16,'catalog',32)
    call('g_ticket');h('413b87'+d(PHASE));j('85')
    checked('g_source')
    checked('g_target')
    ok()
    for op,value in [('bind',2),('seal',3)]:
        begin('g_'+op)
        checked('g_auth')
        tpm(op);match(TPM,'ack',19)
        setval(PHASE,value)
        checked('g_auth')
        ok()

    # Scan every non-payload sector in bounded chunks, including the second
    # bank and gaps. Scratch is reused, never backed by a host-provided map.
    begin('g_free')
    for i,(start,n) in enumerate(gaps()):
        steps,tail=divmod(n,2048)
        if steps:
            setval(0xe50,start)
            L('g_gap_'+str(i))
            h('458b87'+d(0xe50)+'41b900001000');checked('g_read')
            dst(BUF);h('31c0');count(131072);h('f348af');j('85')
            h('418187'+d(0xe50)+d(2048)+'4181bf'+d(0xe50)+d(start+steps*2048));j('82','g_gap_'+str(i))
        if tail:
            read(start+steps*2048,tail*512)
            dst(BUF);h('31c0');count(tail*64);h('f348af');j('85')
    ok()

    begin('g_torn')
    L('g_byte');h('ac 84c0');j('84','g_advance')
    h('3a07');j('85')
    L('g_advance');h('48ffc7 ffc9');j('85','g_byte')
    ok()

    begin('g_marker')
    read(MARKER,512)
    src(BUF);dst(CLAIM);count(64);h('f348a5')
    state(PHASE,2);j('84','g_pending')
    state(PHASE,3);j('84','g_final_mix')
    # A partial first write needs the complete signed ticket prefix.
    dst(CLAIM);h('31c0');count(64);h('f348af');j('84','g_blank_marker')
    match(CLAIM,'pending',40)
    src(CLAIM);dst('pending');count(512);checked('g_torn')
    L('g_blank_marker')
    ok()
    L('g_pending');match(CLAIM,'pending',512);ok()
    # A torn publication may only contain bytes from the pending and final
    # identities. Even the spent ticket rejects a new blank destination.
    L('g_final_mix')
    src(CLAIM);dst('pending');r('4c8d15','release_marker');count(512)
    L('g_claim_byte');h('ac 3a07');j('84','g_claim_next')
    h('413a02');j('85')
    L('g_claim_next');h('48ffc7 49ffc2 ffc9');j('85','g_claim_byte')
    ok()

    begin('g_stable')
    checked('g_auth')
    read(MARKER,512);match(BUF,CLAIM,512)
    ok()

    def pointer(name):return BANK if name=='bank' else 'part_'+name
    def empty(n):dst(BUF);h('31c0');count(n//8);h('f348af');j('85')
    begin('g_contents')
    checked('g_free')
    setval(TAIL,0)
    for name,at,k in PLAN:
        n=k*S
        ref=pointer(name)
        read(at,n)
        state(MODE,1);j('84','g_empty_'+name)
        state(TAIL,0);j('85','g_empty_'+name)
        compare(BUF,ref,n);j('84','g_done_'+name)
        state(MODE,2);j('85')
        src(BUF);dst(ref);count(n);checked('g_torn')
        setval(TAIL,1)
        go('g_done_'+name)
        L('g_empty_'+name);empty(n)
        L('g_done_'+name)
    ok()

    def write(name,at,n,ref):
        msg(name)
        L('g_write_'+name)
        io_head();request(at,n)
        if isinstance(ref,int):h('498d87'+d(ref))
        else:r('488d05',ref)
        h('4889442420 ff5120');check()
        checked('g_barrier')
        clear(BUF,n);read(at,n);match(BUF,ref,n)
    def publish(tag,ref):
        checked('g_stable')
        compare(CLAIM,ref,512);j('84','g_same_'+tag)
        write(tag,MARKER,512,ref)
        src(ref);dst(CLAIM);count(64);h('f348a5')
        L('g_same_'+tag)
        checked('g_barrier')
        checked('g_stable')
    begin('g_payload')
    for name,at,k in PLAN:
        n=k*S
        ref=pointer(name)
        checked('g_stable')
        read(at,n)
        compare(BUF,ref,n);j('84','g_skip_'+name)
        src(BUF);dst(ref);count(n);checked('g_torn')
        write(name,at,n,ref)
        L('g_skip_'+name)
    ok()

    begin('g_replace')
    h('49837f6001');j('85')
    call('g_ticket')
    h('83f801');j('82')
    h('83f803');j('87')
    h('418987'+d(PHASE)+'418987'+d(MODE))
    checked('g_auth')
    checked('g_load')
    msg('trusted')
    checked('g_marker')
    checked('g_contents')
    checked('g_stable')
    state(PHASE,3);j('84','g_sealed')
    state(PHASE,2);j('84','g_resume')
    msg('blank')
    publish('stage','pending')
    checked('g_bind')
    msg('bound')
    go('g_fill')
    L('g_resume');msg('resume')
    L('g_fill')
    checked('g_payload')
    checked('g_barrier')
    setval(MODE,3)
    checked('g_contents')
    checked('g_stable')
    checked('record')
    msg('compared')
    checked('g_seal')
    msg('spent')
    go('g_publish')
    L('g_sealed');msg('sealed')
    L('g_publish')
    publish('publish','release_marker')
    checked('g_contents')
    checked('g_stable')
    checked('record')
    msg('verified')
    ok()
    L('g_fail');h('b8ffffffff 4883c438 c3')
    L('g_end')
    for name in ['trusted','blank','stage','bound','resume',*[s[0] for s in PLAN],
                 'compared','spent','sealed','publish','verified']:
        data['g_msg_'+name]=b'PZ43G:'+name.upper().encode()+b'\r\n\0'

def selector(pair,pin,primary,catalog,eui):
    if not __debug__:raise RuntimeError('enable link checks')
    assert (media.N,abi.LBA,abi.BANK)==(131072,100016,1572864)
    assert BANK+abi.BANK<=BUF and BUF+abi.BANK<=LIMIT
    spans,parts=layout(pair,pin,primary)
    if spans[0]!=('file',3591,21):raise ValueError('unsupported EFI extent')
    info=policy(pair,pin,primary,catalog,eui)
    body=dict(files=parts['directories']+parts['file'],fat2=parts['fat2'],fat1=parts['fat1'],
              backup=parts['backup'],volume=parts['vbr']+parts['fsinfo'],rear=parts['rear'],
              front=parts['front'][512:],pmbr=parts['front'][:512])
    assert all(len(body[s])==n*S for s,_,n in PLAN[1:])
    payload={'part_'+k:v for k,v in body.items()}
    payload.update(info)
    pack=manager.pack
    def finish(a,ro):
        emit(a,payload)
        base=manager.align(manager.TEXT+len(a.raw),4096)
        data=bytearray(ro.ljust(512,b'\0'))
        for key,b in payload.items():
            assert key not in a.labels
            a.labels[key]=base+len(data)
            data.extend(b)
            data.extend(bytes(-len(data)%16))
        assert sum(n for _,n in gaps())+sum(n for _,_,n in PLAN)+1==media.N
        assert not any(name in a.labels for name in ('try_bank','repair_write','rel_write'))
        return pack(a,bytes(data),state_bytes=LIMIT)
    with patch.object(prev,'Scan',Link),patch.object(manager,'pack',finish):
        return prev.selector(pair,pin)
