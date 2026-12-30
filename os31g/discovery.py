"""R31-G literal native PCI configuration-mechanism-1 bus-0 inventory.

No config data writes. Each of all 256 BDFs is probed independently.
The caller's interrupt flag, CF8 latch and nonvolatile GPRs are preserved.
"""
import struct
BASE=0x192000
MAGIC=b'PZDEV001'
COUNT=8;MATCHES=0x10;ACCEPTED=0x18;STATUS=0x20;SCANS=0x28
ID=0x30;CLASSREV=0x38;COMMAND=0x40;HEADER=0x48;IDETIM=0x50
TABLE=0x100;STRIDE=44;CAPACITY=256

def emit(a):
    h,l,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x&0xffffffff).hex()
    def br(cc,label):j('0f'+cc,label)
    def setq(off,val):h('49c74424'+f'{off:02x}'+d(val))
    def cfg(off):
        h('89d8')
        if off:h('83c8'+f'{off:02x}')
        j('e8','dev_cfg_read')
    l('dev_discover')
    h('9c fa 53 55 4154 4155 4156 fc')
    h('4d8da7'+d(BASE))
    h('49833c2400');br('85','dev_repeat')
    h('4c89e7 31c0 b900060000 f348ab')
    h('48b8'+MAGIC.hex()+' 49890424')
    # Read and save the existing address latch. Only writes are CF8.
    h('66baf80c ed 4189c6')
    h('4d8dac24'+d(TABLE)+' bb00000080')
    l('dev_bdf_loop')
    cfg(0)
    h('663dffff');br('84','dev_next_bdf')
    h('41895d00 41894504')
    # Capture raw header dwords, not inferred BAR sizes. Offsets 0x10
    # through 0x24 have header-specific meanings for bridges.
    for dest,src in ((8,8),(12,4),(16,12),(20,16),(24,20),(28,24),
                     (32,28),(36,32),(40,36)):
        cfg(src);h('418945'+f'{dest:02x}')
    h('49ff442408')
    # Intel PIIX3/PIIX4 IDE only; class/subclass 01/01, legacy
    # secondary mode, PCI I/O decode, type 0 (multifunction allowed).
    h('418b4504 3d86801070');br('84','dev_ide_class')
    h('3d86801171');br('85','dev_next_record')
    l('dev_ide_class')
    h('418b4508 c1e810 3d01010000');br('85','dev_next_record')
    h('41f7450800040000');br('85','dev_next_record')
    h('41f7450c01000000');br('84','dev_next_record')
    h('41f7451000007f00');br('85','dev_next_record')
    # PIIX IDETIM upper word bit15 enables secondary legacy decode.
    cfg(0x40)
    h('a900000080');br('84','dev_next_record')
    h('49ff442410 49837c241001');br('85','dev_next_record')
    h('4989442450 49895c2418')
    for src,dest in ((4,ID),(8,CLASSREV),(12,COMMAND),(16,HEADER)):
        h('418b45'+f'{src:02x}'+' 49894424'+f'{dest:02x}')
    l('dev_next_record')
    h('4983c52c')
    l('dev_next_bdf')
    h('49ff442428 81c300010000 81fb00000180');br('82','dev_bdf_loop')
    # Restore original config-address latch; do not touch CFC on exit.
    h('4489f0 66baf80c ef')
    h('49837c241001');br('84','dev_success')
    h('49837c241000');br('84','dev_absent')
    h('48c7c0efffffff');j('e9','dev_refusal')
    l('dev_absent');h('48c7c0edffffff')
    l('dev_refusal')
    h('4989442420')
    for off in (ACCEPTED,ID,CLASSREV,COMMAND,HEADER,IDETIM):setq(off,0)
    j('e9','dev_done')
    l('dev_success')
    h('31c0')
    j('e9','dev_done')
    l('dev_repeat')
    h('48c7c0eaffffff')
    l('dev_done')
    h('415e 415d 415c 5d 5b 9d c3')
    # EAX contains full CF8 address; only DX/EAX scratch.
    l('dev_cfg_read')
    h('66baf80c ef 66bafc0c ed c3')
