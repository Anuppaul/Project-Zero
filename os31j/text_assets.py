"""Native SDK text: pinned byte placement, literal x86-64 wrapper."""
import hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CAT='ce8c9ebfff8b1e89d1d2f74dae8dfc00691c14ebd0492d7fdd8a03f46eb9b672'
PINS={290:(178875,0,'3e5892fde428acc72a30287f9e8c2cf048fab858f21f63962b268becc653d63b'),292:(1657,0,'351a59f466d3f2c2a7997568d9c0ad0ca42e0bdeadb6624878098c0923069da7'),177:(387272,1,'dceb0461f3034dae2981bf85abf7afd20d435f07533c64be22e7f6c48e1d2e29'),133:(15656,1,'85969457f32484da81ba8f9d4f9dec829f992045b26cef1c3476775080248249'),291:(447073,1,'10af6a148901c95c2e907065a26620298c6dcbf41b1266354c50b4a79e8067f8')}
TCTL=0x1aa000;SCRATCH=0x1ab000;RECORDS=SCRATCH+0x100
BACK=0x1b0000;STACK=0x35d000;CANVAS=0x35e000;CAP=768
MAGIC=b'PZTXT001'
def assets():
    raw=(ROOT/'r30w/expanded.pzc').read_bytes();assert hashlib.sha256(raw).hexdigest()==CAT
    magic,ver,count,total,zero=struct.unpack_from('<8s4I',raw);cursor=24+56*count
    assert (magic,ver,total,zero)==(b'PZCAT01\0',1,len(raw)-cursor,0)
    got={}
    for i in range(count):
        k,v,n,align,mode,z,digest=struct.unpack_from('<6I32s',raw,24+i*56);data=raw[cursor:cursor+n];cursor+=n
        assert len(data)==n
        if k in PINS:
            assert k not in got and (v,align,z)==(1,16,0)
            assert (n,mode,hashlib.sha256(data).hexdigest())==PINS[k] and hashlib.sha256(data).digest()==digest
            got[k]=data
    assert cursor==len(raw) and set(got)==set(PINS)
    return got

def rodata(a,READY,ro,window_rodata=None):
    if window_rodata is None:
        import window
        window_rodata=window.rodata
    blob=bytearray(READY);a.labels['text_sources_start']=ro+len(blob)
    blob.extend(window_rodata(a,ro+len(blob)));a.labels['text_sources_end']=ro+len(blob)
    entries=assets()
    for k in (177,133,291):
        while (ro+len(blob))%16:blob.append(0)
        a.labels[f'text_id{k}']=ro+len(blob);blob.extend(entries[k])
    return bytes(blob)

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x&0xffffffff).hex()
    def br(c,lab='text_bad'):j('0f'+c,lab)
    def go(lab):j('e9',lab)
    def call(lab):j('e8',lab)
    def store(off):h('498987'+d(TCTL+off))
    def load(off):h('498b87'+d(TCTL+off))
    def setq(off,x):h('49c787'+d(TCTL+off)+d(x))
    def inc(off):h('49ff87'+d(TCTL+off))
    def field(off,x):h('41c787'+d(SCRATCH+off)+d(x))
    def lea_rdi(off):h('498dbf'+d(off))
    def lea_rdx(off):h('498d97'+d(off))
    def lea_r8(off):h('4d8d87'+d(off))
    # CPU feature checks before enabling SSE; task scheduler retains TS gating.
    L('text_init');h('53 52 51 b801000000 0fa2 81e200000006 81fa00000006');br('85','text_no_sse')
    h('0f20c0 4883e0f3 4883c802 0f22c0 0f20e0 480d00060000 0f22e0 59 5a 5b');go('text_init_core')
    L('text_no_sse');h('59 5a 5b 48c7c0a1ffffff c3')
    L('text_init_core');h('57 51 4983bf'+d(TCTL)+'00');br('85','text_init_bad')
    lea_rdi(TCTL);h('31c0 b9000c0000 fc f348ab')
    lea_rdi(CANVAS);h('31c0 b900280000 f348ab')
    h('48b8'+MAGIC.hex());store(0);h('31c0 59 5f c3')
    L('text_init_bad');h('48c7c0eaffffff 59 5f c3')
    # CLI prevents borrowed SDK stack/red-zone interruption. Restore IF at exit.
    L('text_draw');h('9c fa');call('text_draw_core');h('9d c3')
    L('text_draw_core');h('53 55 51 52 56 57 4150 4151 4152 4153 4154 4155 4156')
    h('4989e6 48bb'+MAGIC.hex()+' 49399f'+d(TCTL));br('85','text_uninit');inc(8)
    h('4881f87f020000');br('87');h('4881fae0010000');br('83');h('4881f900010000');br('87')
    h('4183f805');br('82');h('4181f840010000');br('87');h('4183fb30');br('82');h('4183fb40');br('87')
    h('4181f9ffffff00');br('87');h('4181faffffff00');br('87')
    h('89c3 4401c3 81fb80020000');br('87');h('89d3 4401db 81fbe0010000');br('87')
    j('488d1d','text_sources_start');h('4839de');br('82');h('4889f3 4801cb');br('82')
    j('488d2d','text_sources_end');h('4839eb');br('87')
    store(64);h('4889d0');store(72);h('4889c8');store(32);h('4489c0');store(80);h('4489d8');store(88)
    h('4489c8 4589d5 49c1e520 4c09e8');store(96);h('4889f0');store(104)
    setq(40,0);setq(48,0);setq(112,0)
    h('498da7'+d(STACK));lea_rdi(SCRATCH);h('31c0 b9000a0000 fc f348ab')
    # ID290 descriptor, the exact immutable rule and Unicode data pointers.
    j('488d05','text_id177');h('498987'+d(SCRATCH));field(8,PINS[177][0])
    j('488d05','text_id133');h('498987'+d(SCRATCH+16));field(24,PINS[133][0])
    h('498bbf'+d(TCTL+104)+' 498bb7'+d(TCTL+32));lea_rdx(SCRATCH);h('b920000000');lea_r8(RECORDS);h('41b9'+d(CAP));call('text_id290')
    h('4885c0');br('88','text_refuse');h('483d'+d(CAP));br('87');store(40)
    # The exact SDK raster operates on one line: reject LF marker before painting.
    h('4889c1');lea_rdi(RECORDS);h('4885c9');br('84','text_canvas')
    L('text_record_loop');h('833fff');br('84','text_unsupported');h('4883c718 48ffc9');br('85','text_record_loop')
    L('text_canvas');load(80);h('410faf87'+d(TCTL+88));store(112);h('89c1')
    lea_rdi(CANVAS);load(96);h('48c1e820 f3ab')
    # ID292 descriptor: dimensions, origin(s), ink, opacity and atlas pointer.
    load(80);h('418987'+d(SCRATCH+0x40));load(88);h('418987'+d(SCRATCH+0x44))
    field(0x48,4);field(0x4c,40);load(96);h('418987'+d(SCRATCH+0x50));field(0x54,256)
    j('488d05','text_id291');h('498987'+d(SCRATCH+0x58));field(0x60,PINS[291][0])
    lea_rdi(CANVAS);h('498bb7'+d(TCTL+112));lea_rdx(SCRATCH+0x40);h('b930000000');lea_r8(RECORDS);h('4d8b8f'+d(TCTL+40));call('text_id292')
    h('4885c0');br('88','text_refuse');store(48)
    # Native rectangle publish into 640x480 BGR0, after all checks succeed.
    load(72);h('69c0000a0000 418b8f'+d(TCTL+64)+' 8d0488 498dbc07'+d(BACK))
    h('498db7'+d(CANVAS)+' 458ba7'+d(TCTL+80)+' 458baf'+d(TCTL+88))
    L('text_publish_row');h('4889fa 4489e1 fc f3a5 488dba000a0000 41ffcd');br('85','text_publish_row')
    inc(16);h('31c0');store(56);go('text_return')
    L('text_unsupported');h('48c7c0a1ffffff');go('text_refuse')
    L('text_bad');h('48c7c0eaffffff')
    L('text_refuse');inc(24);store(56);go('text_return')
    L('text_uninit');h('48c7c0eaffffff')
    L('text_return');h('4c89f4 415e 415d 415c 415b 415a 4159 4158 5f 5e 5a 59 5d 5b c3')
    entries=assets()
    for k in (290,292):
        while len(a.raw)%16:a.h('90')
        L(f'text_id{k}');a.raw.extend(entries[k])
