"""R31-M literal x86-64 native provision engine.

The caller selects exactly one explicitly claimed, writable 64 MiB medium.
Engine verifies ALL 131072 sectors before any write. Each original sector must
match the canonical claimed template or be zero, except sector 100000 which must
match the claim exactly. The rule permits whole-sector partial writes but not
recovery after torn/unknown bytes. Data chunks are flushed before the primary
header; a full template readback follows another flush, then the claim is
converted to the release identity with flush and readback. Real device
atomicity is not inferred.

Native ABI: prov_run() R15=manager state, RAX=0 or nonzero error; preserves
nonvolatile GPRs. rel_read/rel_write receive RCX=LBA, RDX=bytes, R8=buffer;
rel_flush has no arguments. All code below is literal instructions.
"""
import struct
SECTOR_BYTES=512
CHUNK_BYTES=0x80000
CHUNK_SECTORS=CHUNK_BYTES//SECTOR_BYTES
CHUNKS=128
MARKER_LBA=100000
MARKER_CHUNK,MARKER_SECTOR=divmod(MARKER_LBA,CHUNK_SECTORS)
CTL=0x1000
PHASE=CTL+8;DIRTY_COUNT=CTL+16;WRITE_COUNT=CTL+24;CURRENT_CHUNK=CTL+32
RESULT=CTL+40;SCANNED_COUNT=CTL+48;VERIFIED_COUNT=CTL+56
DIRTY=0x1100;BUFFER=0x2000
MAGIC=b'PZPROVC1'

# prov_table: 128 LE u32 offsets relative to prov_table, each points to an
# immutable >=16-byte aligned CHUNK_BYTES template (shared zero chunks allowed).
# prov_claim and prov_identity: complete, >=16-byte aligned 512-byte sectors.
# Template is deployment image with LBA100000 changed to prov_claim.
def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def go(name):j('e9',name)
    def br(cc,name):j('0f'+cc,name)
    def call(name):j('e8',name)
    def test(name='prov_return'):
        h('4885c0');br('85',name)
    def set_(off,n):h('49c787'+d(off)+d(n))
    def inc(off):h('49ff87'+d(off))
    def chunk():h('49899f'+d(CURRENT_CHUNK))
    def phase(n,label):set_(PHASE,n);L(label);h('90')
    def lea_buf(reg):h({'r8':'4d8d87','rdi':'498dbf'}[reg]+d(BUFFER))
    def read_marker():
        h('b9'+d(MARKER_LBA)+'ba00020000');lea_buf('r8');call('rel_read')
    def ptr():
        # EBX is trusted index; R12 receives prov_table + offset[index].
        j('4c8d25','prov_table');h('418b049c 4901c4')
    def read_chunk():
        h('89d9 c1e10a ba'+d(CHUNK_BYTES));lea_buf('r8');call('rel_read')
    def write_chunk():
        ptr();h('89d9 c1e10a ba'+d(CHUNK_BYTES)+'4d89e0');call('rel_write')
    def compare_chunk():
        h('4c89e6');lea_buf('rdi');h('b9'+d(CHUNK_BYTES//8)+'fc f348a7')
    def dirty_byte_cmp():h('4180bc1f'+d(DIRTY)+'00')
    def sector_addresses():
        # R13D is sector offset within chunk; EAX=offset in bytes.
        h('4489e8 c1e009 498d3404 498dbc07'+d(BUFFER))
    def compare_sector():
        sector_addresses();h('b940000000 fc f348a7')

    # Preserve RBX, RSI, RDI, R12, R13; reserve native caller shadow area.
    L('prov_run');h('53 56 57 4154 4155 4883ec20 fc')
    h('498dbf'+d(CTL)+'31c0 b940000000 f348ab')
    h('48b8'+MAGIC.hex()+'498987'+d(CTL))
    # Independent exact claim check (manager's discovery is not enough).
    read_marker();test()
    j('488d35','prov_claim');lea_buf('rdi');h('b940000000 f348a7')
    br('85','prov_bad_sector')
    # Preflight entire destination BEFORE issuing any write. All sectors
    # already equal -> clean. Otherwise inspect each sector.
    h('31db')
    L('prov_scan_chunk');chunk();read_chunk();test();inc(SCANNED_COUNT)
    ptr();compare_chunk();br('84','prov_scan_next_chunk')
    h('41c6841f'+d(DIRTY)+'01');inc(DIRTY_COUNT);h('4531ed')
    L('prov_scan_sector');compare_sector();br('84','prov_scan_next_sector')
    # Claim sector is never permitted to be all-zero by resume rule.
    h('83fb'+f'{MARKER_CHUNK:02x}');br('85','prov_scan_zero_sector')
    h('4181fd'+d(MARKER_SECTOR));br('84','prov_bad_sector')
    L('prov_scan_zero_sector')
    sector_addresses();h('31c0 b940000000 f348af');br('85','prov_bad_sector')
    L('prov_scan_next_sector')
    h('41ffc5 4181fd'+d(CHUNK_SECTORS));br('82','prov_scan_sector')
    L('prov_scan_next_chunk')
    h('ffc3 81fb'+d(CHUNKS));br('82','prov_scan_chunk')
    phase(1,'prov_phase_preflight')

    # Dirty non-header chunks written ascending. Do not publish primary
    # GPT/MBR chunk until prior writes are flushed.
    h('bb01000000')
    L('prov_write_next');chunk();dirty_byte_cmp();br('84','prov_write_next_chunk')
    write_chunk();test();inc(WRITE_COUNT);phase(2,'prov_phase_data_written')
    L('prov_write_next_chunk');h('ffc3 81fb'+d(CHUNKS));br('82','prov_write_next')
    call('rel_flush');test();phase(3,'prov_phase_data_flushed')
    h('31db');chunk();dirty_byte_cmp();br('84','prov_header_clean')
    write_chunk();test();inc(WRITE_COUNT)
    L('prov_header_clean');phase(4,'prov_phase_header_written')
    call('rel_flush');test();phase(5,'prov_phase_flushed')

    # Full exact readback, including all previously empty sectors.
    h('31db')
    L('prov_verify_chunk');chunk();read_chunk();test();ptr();compare_chunk()
    br('85','prov_bad_sector');inc(VERIFIED_COUNT)
    h('ffc3 81fb'+d(CHUNKS));br('82','prov_verify_chunk')
    phase(6,'prov_phase_verified')

    # Marker conversion is the last, separate sector write. No further seed
    # writes after conversion. Success requires flush and exact readback.
    h('b9'+d(MARKER_LBA)+'ba00020000');j('4c8d05','prov_identity')
    call('rel_write');test();phase(7,'prov_phase_identity_written')
    call('rel_flush');test();phase(8,'prov_phase_identity_flushed')
    read_marker();test();j('488d35','prov_identity');lea_buf('rdi')
    h('b940000000 fc f348a7');br('85','prov_bad_sector')
    phase(9,'prov_phase_identity_verified');h('31c0');go('prov_return')
    L('prov_bad_sector');h('48c7c0'+d(-74))
    L('prov_return');h('498987'+d(RESULT)+'4883c420 415d 415c 5f 5e 5b c3')
