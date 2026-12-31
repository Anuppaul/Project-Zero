"""Resident DBES generation. All placement, relative linking and PE writes execute in guest."""
from abi42 import *

def emit(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n='db_link_bad'):j('0f'+c,n)
    def call(n):j('e8',n)
    def field(off,x):h('41c785'+d(off)+d(x))
    def store(*offsets):
        for off in offsets:h('418985'+d(off))
    # RBP control, R12 immutable plan, R13 new file, R14 loaded source.
    L('db_link')
    j('4c8d25','db_plan');j('4c8d35','imagebase')
    h('4d8daf'+d(OUT+512)+'498dbf'+d(OUT)+'31c0 b9'+d(BANK//8)+'fc f348ab')
    h('48b8'+b'PZLINK42'.hex()+'49390424');br('85')
    h('41817c242c'+d(END));br('85')
    h('418b442408 3d0f270000');br('83')
    h('ffc0 894518 41898508feffff 8b4504 4189850cfeffff')
    h('48b8'+TAG.hex()+'49898500feffff 488d7520 498dbd20feffff 6a0459 f348a5')
    # Compute section RVAs and 512-byte raw offsets from sizes, with overflow
    # prevented by the profile bounds. Emit the PE32+ header into zeroed RAM.
    for off,x in [(0,0x5a4d),(60,128),(128,0x4550),(132,0x48664),(148,0x2200f0),
        (152,0x20b),(164,END-256),(168,4096),(172,4096),(176,0x400000),
        (184,4096),(188,512),(212,1024),(220,0x140000a),(224,1<<20),
        (232,65536),(240,1<<20),(248,65536),(260,16),(308,12),
        (404,4096),(412,1024),(480,END),(488,512),(520,12),(528,512)]:
        field(off,x)
    for i,(name,flags) in enumerate([(b'.text',0x60000020),(b'.rdata',0x40000040),
                                      (b'.data',0xc0000040),(b'.reloc',0x42000040)]):
        offset=392+40*i
        h('48b8'+name.ljust(8,b'\0').hex()+'498985'+d(offset))
        field(offset+36,flags)
    h('418b442410 3d00001000');br('87')
    h('a9ff0f0000');br('85')
    store(156,400,408)
    h('0500040000');store(452)
    h('89c3 05000c0000');store(444)
    h('89c2 418b442414 3d00001000');br('87')
    store(440)
    h('05ff010000 2500feffff');store(448)
    h('01c3 01c2 0500040000');store(160)
    h('89d8');store(492)
    h('0500020000');store(532)
    h('0500020000 3d'+d(BANK-512));br('87')
    h('894514 41898510feffff 8d82ff0f0000 2500f0ffff');store(484)
    h('4189841d00020000 41c7841d040200000c000000 41c7841d0802000060a00000')
    h('8d8800004000 41894c1d60 05'+d(END));store(304,524)
    h('0500100000');store(208)
    # The two page-sized modules exchange locations each generation. The
    # remaining immutable spans stay page aligned. No mutable page is copied.
    h('418b442418 a9ff0f0000');br('85')
    h('3d00100000');br('82')
    h('8d8800100000 413b4c2410');br('87')
    h('498db600100000 498dbd00040000 8d88 00f0ffff c1e903 f348a5')
    h('4881c600100000 b900020000 f348a5 4881ee00200000 b900020000 f348a5 4881c600100000')
    h('418b4c2410 29c1 81e900100000 c1e903 f348a5')
    h('418b4c2414 f3a4')
    # Validate the link directory and write every displacement using the
    # canonical source and target RVAs. A call site may itself have moved.
    h('4d8d9d00f4ffff 418b5c2428 418b4c241c 81f900200000');br('87')
    h('85c9');br('84')
    h('8d04cb 412b442410 2d00100000 413b442414');br('85')
    h('418b442410 0500100000 39c3');br('82')
    h('4c01f3')
    L('db_record')
    h('8b03 3d00100000');br('82')
    h('8d90 04f0ffff 413b542410');br('87')
    call('db_place');h('89c7 8b4304 413b85d0000000');br('87')
    call('db_place');h('29f8 83e804 4189043b 4883c308 ffc9');br('85','db_record')
    # Generate F8's exact identity lookup. Resolve against the current
    # launchable catalog each time, so removal and revocation still apply.
    h('418b442420');call('db_dest');h('c607b8 8b4504 894701 4883c705')
    for blob in ('bb0001000039849d','00050000740cffc3','81fb2001000072ed','31dbc3cccccccccc'):
        h('48b8'+blob+'48ab')
    h('418b442424');call('db_dest')
    h('8b4518 6a0a5e 6a0459')
    L('db_digit');h('31d2 f7f6 80c230 88540fff ffc9');br('85','db_digit')
    h('4c89e0 4c29f0 4c01d8 8b5518 895008 8b5504 89500c 31c0 c3')
    L('db_place');h('f6451801');br('84','db_same')
    h('412b442418 3d00200000');br('83','db_restore')
    h('3500100000')
    L('db_restore');h('4103442418')
    L('db_same');h('c3')
    L('db_dest');h('3d00100000');br('82','db_dest_bad')
    h('8d9030f0ffff 413b542410');br('87','db_dest_bad')
    h('498d3c03 c3')
    L('db_dest_bad');h('4883c408')
    L('db_link_bad');h('b801000000 c3')
