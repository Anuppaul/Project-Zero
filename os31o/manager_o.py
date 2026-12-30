"""R31-O Secure Boot-qualified native UEFI release-manager boundary.
Python arranges constants and PE sections only.
"""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/'os31-boot'))
from build import Bytes,TEXT,BASE,align
MARKER_LBA=100000
LAST_BLOCK=131071
MARKER=b'PZRELID1'+struct.pack('<Q',LAST_BLOCK)+bytes(496)
BLOCK_GUID=bytes.fromhex('215b4e965964d2118e3900a0c969723b')
RELEASE_FIRST=100001
RELEASE_LAST=108207
STATE_BYTES=0x220000

def emit(a,mode,debug_trace=False):
    assert mode in (0,1,2,3,4,5)
    h,L,r,q=a.h,a.l,a.r,a.q
    def b(cond,dest):r('0f'+cond,dest)
    def test(dest='rel_fail'):h('4885c0');b('85',dest)
    def msg(label):r('488d0d',label);r('e8','rel_receipt')
    def imm32(x):return struct.pack('<I',x).hex()
    L('entry')
    # MS x64 preserved state; seven pushes align call stack then 64-byte shadow.
    h('53 56 57 4154 4155 4156 4157 4883ec40 fc 4989cc 4989d5')
    r('4c8d3d','release_state')
    r('e8','rel_uart_init');msg('rel_begin_message')
    h('4d85e4');b('84','rel_fail');h('4d85ed');b('84','rel_fail')
    h('41f6c507');b('85','rel_fail')
    h('48b8');q(0x5453595320494249);h('49394500');b('85','rel_fail')
    h('41837d0c78');b('82','rel_fail');h('41837d1400');b('85','rel_fail')
    h('4d8b7560 4d85f6');b('84','rel_fail');h('41f6c607');b('85','rel_fail')
    h('48b8');q(0x56524553544f4f42);h('493906');b('85','rel_fail')
    h('41817e0c40010000');b('82','rel_fail');h('41837e1400');b('85','rel_fail')
    for off in (0x48,0x98,0xc8,0xd0,0x138):
        h('4983be'+imm32(off)+'00');b('84','rel_fail')
    # Require firmware Secure Boot active and SetupMode disabled before I/O.
    h('4c89e9');r('e8','o_secure_gate');test()
    # LocateHandleBuffer(ByProtocol,&BlockIoGuid,NULL,&count,&handles).
    h('b902000000');r('488d15','rel_block_guid');h('4531c0 4d8d0f 498d4708 4889442420')
    h('41ff9638010000');test()
    h('49837f0000');b('84','rel_scan_bad')
    h('49817f0080000000');b('87','rel_scan_bad')
    h('49837f0800');b('84','rel_fail');h('31db')
    L('rel_scan_loop')
    h('493b1f');b('83','rel_scan_done')
    h('498b4708 488b0cd8 4885c9');b('84','rel_scan_next')
    r('488d15','rel_block_guid');h('4d8d4730 49c7473000000000')
    h('41ff9698000000');test('rel_scan_next')
    h('498b4730 4885c0');b('84','rel_scan_next')
    h('4c8b5008 4d85d2');b('84','rel_scan_next')
    # EFI_BLOCK_IO_MEDIA present + whole disk + writable + 512 B + exact geometry.
    h('41807a0501');b('85','rel_scan_next')
    h('6641837a0600');b('85','rel_scan_next')
    h('41817a0c00020000');b('85','rel_scan_next')
    h('418b4a10 83f910');b('87','rel_scan_next')
    h('8d51ff 85d1');b('85','rel_scan_next')
    h('49817a18'+imm32(LAST_BLOCK));b('85','rel_scan_next')
    for off in (0x18,0x20,0x28):h('488378'+f'{off:02x}'+'00');b('84','rel_scan_next')
    h('4889c1 418b12 41b8'+imm32(MARKER_LBA)+' 41b900020000')
    # RDX=MediaID; fifth arg=512-byte aligned marker scan buffer.
    h('4d8d9700020000 4c89542420 ff5018');test('rel_scan_next')
    h('498db700020000');r('488d3d','release_marker');h('b940000000 f348a7');b('85','rel_scan_next')
    h('49ff4728 498b4730 49894710 4c8b5008 4d895720 418b12 41895718')
    L('rel_scan_next');h('48ffc3');r('e9','rel_scan_loop')
    L('rel_scan_done')
    h('498b4f08 41ff5648');test()
    h('49837f2801');b('85','rel_fail');msg('rel_target_message')
    if debug_trace:
        for v in b'PZRELDBG':h('b0'+f'{v:02x}'+'e6e9')
        r('488d05','entry');h('482d00100000 b908000000')
        L('rel_debug_base_loop');h('e6e9 48c1e808 ffc9');b('85','rel_debug_base_loop')
        L('rel_debug_gate');h('f390 4180bf000f000001');b('85','rel_debug_gate')
    # Virgin/retry admission: reject existing or malformed release metadata and
    # any invalid V1 signature before publishing the first persistent keyring.
    if mode==1:
        h('b9'+imm32(100001)+' ba00040000 4d8d8700120000');r('e8','rel_read');test()
        h('498dbf00120000 31c0 b980000000 fc f348af');b('85','rel_fail')
        h('b901000000');r('488d15','rel_v1');r('e8','n_release_signature');test()
    h('b9'+imm32(mode));r('e8','auth_init');test()
    if mode in (4,5):
        h('31c9');r('e8','rel_run');test()
        h('49894f40 49895748 4d894750')
        h('b9'+imm32(mode)+' 4c89c2');r('e8','auth_transition');test()
        h('498b4f40 498b5748 4d8b4750 31c0')
    else:
        h('b9'+imm32(mode));r('e8','rel_run')
    L('rel_after_engine');test()
    h('49894f40 49895748 4d894750');msg('rel_success_message')
    h('49837f5001');b('84','rel_mark_v1');h('49837f5002');b('84','rel_mark_v2');r('e9','rel_fail')
    L('rel_mark_v1');msg('rel_v1_message');r('e9','rel_dispatch')
    L('rel_mark_v2');msg('rel_v2_message')
    L('rel_dispatch')
    if mode==0:
        h('498b4f40 498b5748');r('e8','release_launch');r('e9','rel_fail')
    else:r('e9','rel_halt')
    L('rel_scan_bad');h('498b4f08 4885c9');b('84','rel_fail');h('41ff5648');r('e9','rel_fail')
    L('rel_fail');msg('rel_fail_message')
    L('rel_halt');h('fa f4 ebfd')
    # Native wrappers authorize only release-region writes; no GPT/identity writes.
    for name,off in [('read',0x18),('write',0x20)]:
        L('release_'+name);L('rel_'+name)
        h('4883ec38 4885d2');b('84','rel_io_bad_'+name)
        h('48f7c2ff010000');b('85','rel_io_bad_'+name)
        h('4881fa00002000');b('87','rel_io_bad_'+name)
        h('4d85c0');b('84','rel_io_bad_'+name)
        h('41f6c00f');b('85','rel_io_bad_'+name)
        h('4d89c2 4901d2');b('82','rel_io_bad_'+name)
        h('4881f9'+imm32(RELEASE_FIRST));b('82','rel_io_bad_'+name)
        h('4989d2 49c1ea09 49ffca 4901ca');b('82','rel_io_bad_'+name)
        h('4981fa'+imm32(RELEASE_LAST));b('87','rel_io_bad_'+name)
        h('498b4710 4885c0');b('84','rel_io_bad_'+name)
        h('4c8b5008 4d3b5720');b('85','rel_io_bad_'+name)
        h('458b1a 453b5f18');b('85','rel_io_bad_'+name)
        h('41807a0501');b('85','rel_io_bad_'+name)
        h('6641837a0600');b('85','rel_io_bad_'+name)
        h('41817a0c00020000');b('85','rel_io_bad_'+name)
        h('49817a18'+imm32(LAST_BLOCK));b('85','rel_io_bad_'+name)
        h('4c89442420 4989d1 4989c8 4489da 4889c1 ff50'+f'{off:02x}')
        h('4883c438 c3')
        L('rel_io_bad_'+name);h('48b8');q(0x8000000000000002);h('4883c438 c3')
    L('release_flush');L('rel_flush')
    h('4883ec28 498b4f10 4885c9');b('84','rel_flush_bad')
    h('4c8b5108 4d3b5720');b('85','rel_flush_bad')
    h('458b1a 453b5f18');b('85','rel_flush_bad')
    h('41807a0501');b('85','rel_flush_bad');h('6641837a0600');b('85','rel_flush_bad')
    h('ff5128 4883c428 c3')
    L('rel_flush_bad');h('48b8');q(0x8000000000000002);h('4883c428 c3')
    L('release_launch')
    # LoadImage(FALSE,parent,NULL,source,size,&child), then StartImage.
    h('4883ec38 4885c9');b('84','rel_launch_bad')
    h('4885d2');b('84','rel_launch_bad');h('4881fa00002000');b('87','rel_launch_bad')
    h('4989c9 4889542420 498d4758 4889442428 31c9 4c89e2 4531c0')
    L('rel_load_call');h('41ff96c8000000');test('rel_launch_return')
    h('498b4f58 4885c9');b('84','rel_launch_bad')
    h('31d2 4531c0');L('rel_start_call');h('41ff96d0000000')
    L('rel_launch_return');h('4883c438 c3')
    L('rel_launch_bad');h('48b8');q(0x8000000000000002);h('4883c438 c3')
    L('rel_uart_init')
    h('66baf903 30c0 ee 66bafb03 b080 ee 66baf803 b001 ee 66baf903 30c0 ee 66bafb03 b003 ee 66bafa03 b0c7 ee 66bafc03 b00b ee c3')
    L('release_receipt');L('rel_receipt');L('rel_tx_next');h('8a01 84c0');b('84','rel_tx_end')
    h('4188c0 41b900001000 66bafd03')
    L('rel_tx_wait');h('ec a820');b('85','rel_tx_send');h('41ffc9');b('85','rel_tx_wait');r('e9','rel_tx_end')
    L('rel_tx_send');h('66baf803 4488c0 ee 48ffc1');r('e9','rel_tx_next')
    L('rel_tx_end');h('c3')
    while len(a.raw)%16:h('90')
    L('rel_block_guid');a.raw.extend(BLOCK_GUID)
    L('release_marker');a.raw.extend(MARKER)
    for label,value in [('rel_begin_message',f'PZREL:BEGIN:{mode}\r\n'),('rel_target_message','PZREL:TARGET\r\n'),('rel_success_message','PZREL:SUCCESS\r\n'),('rel_v1_message','PZREL:VERSION:1\r\n'),('rel_v2_message','PZREL:VERSION:2\r\n'),('rel_fail_message','PZREL:FAIL\r\n')]:
        L(label);a.raw.extend(value.encode()+b'\0')

def pack(a,ro_blob,aliases=None,state_bytes=STATE_BYTES):
    """Package literals as PE32+ EFI app. State is page-aligned RW/NX.
    aliases maps scratch labels to offsets relative to state. RO payload addresses
    are provided by caller after computing align(TEXT+len(a.raw),4096).
    """
    assert 0x220000<=state_bytes<=0x400000 and not state_bytes%4096
    rva_ro=align(TEXT+len(a.raw),4096)
    rva_data=align(rva_ro+len(ro_blob),4096)
    a.labels['release_state']=rva_data
    for k,v in (aliases or {}).items():
        assert 0x1000<=v<state_bytes and k not in a.labels
        a.labels[k]=rva_data+v
    data=bytearray(512);struct.pack_into('<Q',data,0x80,BASE+rva_data)
    rva_reloc=align(rva_data+state_bytes,4096)
    reloc=struct.pack('<IIHH',rva_data,12,0xa080,0)
    sections=[(b'.text',TEXT,len(a.raw),a.finish(),0x60000020),
              (b'.rdata',rva_ro,len(ro_blob),ro_blob,0x40000040),
              (b'.data',rva_data,state_bytes,bytes(data),0xc0000040),
              (b'.reloc',rva_reloc,len(reloc),reloc,0x42000040)]
    headers=0x400;cursor=headers;table=bytearray();body=bytearray()
    for name,va,vsize,raw,flags in sections:
        size=align(len(raw),512)
        table.extend(struct.pack('<8sIIIIIIHHI',name,vsize,va,size,cursor,0,0,0,0,flags))
        body.extend(raw);body.extend(bytes(size-len(raw)));cursor+=size
    dos=bytearray(0x80);dos[:2]=b'MZ';struct.pack_into('<I',dos,0x3c,len(dos))
    coff=struct.pack('<HHIIIHH',0x8664,len(sections),0,0,0,240,0x22)
    optional=bytearray(240)
    struct.pack_into('<HBBIIIIIQII',optional,0,0x20b,0,0,align(len(a.raw),512),sum(align(len(s[3]),512) for s in sections[1:]),state_bytes,TEXT,TEXT,BASE,4096,512)
    struct.pack_into('<HHHHHHI',optional,40,0,0,0,0,0,0,0)
    struct.pack_into('<IIIHHQQQQII',optional,56,align(rva_reloc+len(reloc),4096),headers,0,10,0x140,0x100000,0x10000,0x100000,0x10000,0,16)
    struct.pack_into('<II',optional,112+5*8,rva_reloc,len(reloc))
    hdr=bytes(dos)+b'PE\0\0'+coff+optional+table
    assert len(hdr)<=headers
    return hdr+bytes(headers-len(hdr))+body
