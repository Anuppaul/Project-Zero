"""Literal x86-64 GPT recovery for the signed, dedicated R43 disk only."""
from pathlib import Path
from unittest.mock import patch
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os43e'))
import native43e as e
from native43e import d,media
from native43e import FIRST,previous,layout

# Private, non-executable scratch beyond the existing identity read buffer.
OLD=0x335000
NEW=0x33e000
PHASE=0x348000
TOTAL=67*512
# Signed front at image offsets 0..33, rear at 34..66 of our snapshot.
PLAN=(('rear_table',131039,32,34),('rear_header',131071,1,66),
      ('front_table',2,32,2),('front_header',1,1,1),('pmbr',0,1,0))

def emit(a):
    h,L,r=a.h,a.l,a.r
    def call(n):r('e8',n)
    def fail(cc='85'):r('0f'+cc,'gpt_fail')
    def check():h('4885c0');fail()
    def checked(n):call(n);check()
    def begin(n):L(n);h('4883ec38 fc')
    def ok():h('31c0 4883c438 c3')
    def msg(n):r('488d0d','gpt_msg_'+n);call('rel_receipt')
    def src(b):h('498db7'+d(b))
    def dst(b):h('498dbf'+d(b))
    def count(n):h('b9'+d(n))
    def compare(buf,ref,n):
        src(buf)
        if isinstance(ref,str):r('488d3d',ref)
        else:dst(ref)
        count(n//8);h('f348a7')
    def transfer(lba,n,pointer,write=False):
        if write:
            assert (lba,n,pointer) in [(at,k*512,'gpt_'+s) for s,at,k,_ in PLAN]
        # Revalidate the original whole-disk BlockIO tuple for each operation.
        h('498b4f10 4885c9');fail('84')
        h('4c8b5108 4d3b5720');fail()
        h('418b12 413b5718');fail()
        h('41807a0501');fail()
        h('6641837a0600');fail()
        h('41817a0c00020000');fail()
        h('49817a18'+d(media.N-1));fail()
        h('418b4210 83f810');fail('87')
        h('448d48ff 4485c8');fail()
        h('41b8'+d(lba)+'41b9'+d(n))
        if write:r('488d05',pointer)
        else:h('498d87'+d(pointer))
        h('4889442420')
        h('ff5120' if write else 'ff5118');check()

    # Reflected IEEE CRC-32 for the fixed 92-byte GPT header and entry arrays.
    # RSI source, ECX nonzero length, EAX result. Never use disk-supplied sizes.
    L('gpt_crc');h('b8ffffffff')
    L('gpt_octet');h('3206 48ffc6 ba08000000')
    L('gpt_bit');h('d1e8');r('0f83','gpt_shifted')
    h('352083b8ed')
    L('gpt_shifted');h('ffca');r('0f85','gpt_bit')
    h('ffc9');r('0f85','gpt_octet')
    h('f7d0 c3')

    # Compare against signed bytes. Accept erased bytes. Only designated
    # strings may also have one single-bit substitution per field.
    begin('gpt_match')
    L('gpt_byte');h('ac 84c0');r('0f84','gpt_next')
    h('3207');r('0f84','gpt_next')
    h('41ffc8');fail('88')
    h('448d48ff 4484c8');fail()
    L('gpt_next');h('48ffc7 ffc9');r('0f85','gpt_byte')
    ok()
    def field(length,allow_bit=False):
        count(length);h('41b801000000' if allow_bit else '4531c0')
        checked('gpt_match')
    def header_crc(offset):
        src(OLD+offset);dst(e.SCRATCH);count(12);h('f348a5')
        h('41c787'+d(e.SCRATCH+16)+'00000000')
        src(e.SCRATCH);count(92);call('gpt_crc')
        h('413b87'+d(OLD+offset+16))

    begin('gpt_read')
    dst(e.SCRATCH);h('31c0');count(64);h('f348ab')
    transfer(media.ID,512,e.SCRATCH)
    compare(e.SCRATCH,'release_marker',512);fail()
    dst(NEW);h('31c0');count(TOTAL//8);h('f348ab')
    transfer(0,34*512,NEW)
    transfer(media.N-33,33*512,NEW+34*512)
    checked('same_nv')
    ok()
    begin('gpt_same')
    checked('gpt_read')
    compare(NEW,OLD,TOTAL);fail()
    ok()

    L('gpt_guard')
    h('4180bf'+d(PHASE)+'02');r('0f84','esp_identity')
    h('4180bf'+d(PHASE)+'01');r('0f84','gpt_same')
    begin('gpt_admit')
    checked('gpt_read')
    src(NEW);dst(OLD);count(TOTAL//8);h('f348a5')
    for name,_,n,slot in PLAN:
        off=slot*512
        compare(OLD+off,'gpt_'+name,n*512);r('0f84','gpt_valid_'+name)
        if name.endswith('header'):
            # An internally consistent but different header is a conflict.
            header_crc(off);fail('84')
        src(OLD+off);r('488d3d','gpt_'+name)
        if name.endswith('header'):
            field(8,True);field(8)
            h('4883c604 4883c704')  # the damaged checksum itself
            field(512-20)
        elif name.endswith('table'):
            for _ in range(2):
                field(56);field(72,True)
            field(16384-256)
        else:field(512)
        L('gpt_valid_'+name)
    h('41c687'+d(PHASE)+'01')
    msg('checked')
    ok()

    # Recheck the admitted snapshot after archive authentication and before
    # a possible bank write. Recreate only the inherited fixed bank operands.
    begin('gpt_bank')
    checked('gpt_same')
    h('89d9 c1e10c 81c1'+d(e.previous.abi.LBA)+'ba'+d(e.previous.abi.BANK)+'4d8d8700200000')
    h('4883c438');r('e9','rel_write')

    begin('gpt_restore')
    # Recheck the ESP and original GPT now that a matching record is selected.
    checked('esp_preflight')
    for name,at,sectors,slot in PLAN:
        offset=slot*512
        n=sectors*512
        compare(OLD+offset,'gpt_'+name,n)
        r('0f84','gpt_skip_'+name)
        checked('gpt_same')
        msg(name)
        L('gpt_write_'+name)
        transfer(at,n,'gpt_'+name,True)
        checked('rel_flush')
        r('488d35','gpt_'+name);dst(OLD+offset);count(n//8);h('f348a5')
        checked('gpt_same')
        L('gpt_skip_'+name)
    # OVMF can repair a missing GPT copy before loading this image, leaving
    # both copies apparently valid in volatile cache. Require a real barrier
    # even on the clean path. Then fetch the complete device snapshot again.
    L('gpt_publish_barrier')
    checked('rel_flush')
    checked('gpt_same')
    for header,table in [(1,2),(66,34)]:
        header_crc(header*512);fail()
        src(OLD+table*512);count(16384);call('gpt_crc')
        h('413b87'+d(OLD+header*512+88));fail()
    checked('esp_identity')
    h('41c687'+d(PHASE)+'02')
    msg('verified')
    h('4883c438');r('e9','esp_restore')
    L('gpt_fail');h('b801000000 4883c438 c3')
    for name in ['checked',*[p[0] for p in PLAN],'verified']:
        L('gpt_msg_'+name);a.raw.extend(b'PZ43F:'+name.upper().encode()+b'\r\n\0')

def selector(pair,pin,primary):
    """Link three explicit call sites in the existing signed recovery image."""
    if not __debug__:raise RuntimeError('enable link checks')
    assert media.N==131072 and media.ID==100000
    assert e.SCRATCH+34*512<=OLD and OLD+TOTAL<=NEW and NEW+TOTAL<=PHASE<e.LIMIT
    prior=e.emit
    def extend(a,spans):
        prior(a,spans)
        def redirect(old,target,site=None):
            found=[i for i,(off,s) in enumerate(a.fix) if s==old and
                   (site is None or off+e.manager.TEXT-1==site)]
            assert len(found)==1,(old,found)
            i=found[0];off,_=a.fix[i]
            assert a.raw[off-1]==0xe8
            a.fix[i]=(off,target)
            a.labels[target+'_site']=e.manager.TEXT+off-1
        redirect('esp_identity','gpt_guard',a.labels['esp_preflight']+5)
        redirect('rel_write','gpt_bank')
        redirect('esp_restore','gpt_restore',a.labels['chosen'])
        emit(a)
        base=e.manager.align(e.manager.TEXT+len(a.raw),4096)
        front=base+512+sum(n*512 for _,_,n in spans)
        for name,_,_,slot in PLAN:a.labels['gpt_'+name]=front+slot*512
    with patch.object(e,'emit',extend):
        img,l=e.selector(pair,pin,primary)
    assert l['esp_front']==l['gpt_pmbr'] and l['esp_rear']==l['gpt_rear_table']
    return img,l
