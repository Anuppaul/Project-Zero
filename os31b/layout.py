"""Pack hand-written x86-64 instruction bytes and the existing native record ABI."""
from pathlib import Path
import gzip, struct, sys
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT/'os31-boot'), str(ROOT/'os31')]
from build import Bytes, package
from media import make
READY = b'Project Zero R31-B | resident ready | COM1 115200 8N1\r\n'

def firmware(a):
    h, L, rel = a.h, a.l, a.r
    def branch(cc, dest='corrupt'):
        rel('0f'+cc, dest)

    # MS x64. Reserve shadow space, fifth argument and padding. Keep handle,
    # system table, boot services, report in r12, r13, r14, r15 respectively.
    L('entry')
    h('53 56 57 4154 4155 4156 4157 4883ec30 fc 4989cc 4989d5')
    rel('4c8d3d','report')
    rel('4c3b3d','anchor')
    branch('85','unrelocated')
    h('4c89ff 31c0 b90c000000 f348ab 4883c708 b913000000 f348ab')
    h('48b8'); a.raw.extend(b'PZBOOT01')
    h('498907 41c7470801000000 41c7470c60000000 4d896f10 4d896718')
    rel('488d05','map'); h('49894720')
    h('4d85e4'); branch('84','invalid')
    h('4d85ed'); branch('84','invalid')
    h('41f6c507'); branch('85','invalid')
    h('48b8'); a.q(0x5453595320494249)
    h('49394500'); branch('85','invalid')
    h('41837d0c78'); branch('82','invalid')
    h('41837d1400'); branch('85','invalid')
    h('4d8b7560 4d85f6'); branch('84','invalid')
    h('41f6c607'); branch('85','invalid')
    h('48b8'); a.q(0x56524553544f4f42)
    h('493906'); branch('85','invalid')
    h('41817e0cf0000000'); branch('82','invalid')
    h('41837e1400'); branch('85','invalid')
    h('49837e3800'); branch('84','invalid')
    h('4983bee800000000'); branch('84','invalid')
    h('4d897750')
    # Fresh capacity and metadata even after a partially completed exit.
    L('capture')
    h('49c7475801000000 49c7472800000100 31c0 49894730 49894738 49894740')
    h('498d4f28 498b5720 4d8d4730 4d8d4f38 498d4740 4889442420')
    h('41ff5638 4885c0'); branch('85','error')
    h('498b4728 4885c0'); branch('84')
    h('483d00000100'); branch('87')
    h('498b4f38 4883f928'); branch('82')
    h('4881f900100000'); branch('87')
    h('f6c107'); branch('85')
    h('41837f4001'); branch('85')
    h('31d2 48f7f1 4885d2'); branch('85')
    h('41894744 498b5f20')
    L('virtual')
    h('48f74310ff0f0000'); branch('85')
    h('4801cb ffc8'); branch('85','virtual')
    # Native R31-A consumer also rejects wrapping ranges and intersections.
    h('49c7475805000000 4c89f9 498b5720 4d8b4728 4d8b4f38')
    rel('e8','payload'); h('4885c0'); branch('85','error')
    # No intervening firmware call. Use the *current* handle and map key.
    h('49ff4768 4c89e1 498b5730')
    L('exit_call')
    h('41ff96e8000000')
    L('exit_return')
    h('4885c0'); branch('84','resident')
    h('49894770 498b5730 49895778 48ba'); a.q(0x8000000000000002)
    h('4839d0'); branch('85','error')
    h('49837f6804'); branch('82','capture')
    rel('e9','error')
    L('corrupt'); h('48b8'); a.q(0x8000000000000021); rel('e9','error')
    L('invalid'); h('48b8'); a.q(0x8000000000000002)
    L('error')
    h('49894748 49837f6800'); branch('85','fail_stop')
    L('return_efi')
    h('4883c430 415f 415e 415d 415c 5f 5e 5b c3')
    L('unrelocated'); h('48b8'); a.q(0x8000000000000001); rel('e9','return_efi')

def resident(a, memory_hook=None, ready=READY):
    h, L, rel = a.h, a.l, a.r
    def fail(cc='85'):
        rel('0f'+cc,'panic')

    # Never return past this point. Switch from the firmware stack to the
    # image-owned, page-aligned 64 KiB stack. R15 owns the handoff record.
    L('resident')
    h('fa fc 498da700200200 31ed 4989a788000000 9c58 49898790000000')
    h('0f20d8 49898798000000')
    h('31c0 49894710 49894718 49894750 49c747580c000000')
    h('4531e4 4531f6 49c7878000000001000000')
    # PZMEM001 on the final firmware snapshot, using only private stack.
    h('498b7f20 498b7728 498b5738 498d8fc0000000 41b840000000 458b4f40')
    rel('e8','memory')
    h('4885c0'); fail()
    h('418b87cc000000 413b4744'); fail()
    if memory_hook is not None:
        rel('e8',memory_hook)
        h('4885c0'); fail()
    # Workspace: queue at +0, request +0x420, take +0x450, response +0x470.
    h('498d9f00100100 4889df 31c0 b900020000 f348ab')
    h('48b8505a4f5351303031 488903 c7430820000000 48c7431001000000')
    h('48c7832804000001000000 48c7833004000001000000')
    h('48b8'); a.raw.extend(b'PZACK002'); h('48898370040000')
    # UART COM1, disable IRQs, 115200 8N1, clear FIFOs, set DTR+RTS.
    h('66bafb03 b003 ee 66baf903 30c0 ee 66bafb03 b080 ee')
    h('66baf803 b001 ee 66baf903 30c0 ee 66bafb03 b003 ee')
    h('66bafa03 b007 ee 66bafc03 b003 ee')
    rel('488d35','message')
    h('41b8'); a.raw.extend(struct.pack('<I',len(ready)))
    rel('e8','tx')
    h('49c7878000000002000000')
    # VM diagnostics only: record, former system table, entry address.
    h('48b8'); a.raw.extend(b'PZLIVE02'); rel('e8','trace')
    h('4c89f8'); rel('e8','trace')
    h('4c89e8'); rel('e8','trace')
    h('4531ed'); rel('488d05','entry'); rel('e8','trace')
    L('poll')
    h('49ff87a0000000 f390 66bafd03 ec a81e')  # only bits 1..4
    fail()
    h('a801'); rel('0f84','poll')
    h('66baf803 ec 440fb6e0')  # r12d = incoming byte
    # Nonzero byte submits as subject 1. Byte zero exercises subject 2,
    # which lacks signal permission. Check denial before returning an ack.
    h('b801000000 4585e4'); rel('0f85','submit')
    h('ffc0')
    L('submit')
    h('48898320040000 4c89a338040000')
    h('498b87a8000000 48898340040000')
    rel('488d3d','grants')
    h('be60000000 4889da b920040000 4c8d8320040000 41b930000000')
    rel('e8','dispatch')
    h('4585e4'); rel('0f85','take')
    h('4883f8f3'); fail()
    h('49ff87b8000000'); rel('e9','reply')
    L('take')
    h('4885c0'); fail()
    h('4889df be20040000 ba02000000 498b8fa8000000 4531c0 4c8d8b50040000')
    rel('e8','queue')
    h('4885c0'); fail()
    h('4c39a350040000'); fail()
    h('498b87a8000000 48398358040000'); fail()
    h('4883bb6004000000'); fail()
    h('48ffc0 48398368040000'); fail()
    h('498987a8000000 498b97b0000000 4c31e2 48c1c207 4801c2 498997b0000000')
    L('reply')
    h('837b0c00'); fail()
    h('498b87a8000000 48898380040000 48ffc0 48394310'); fail()
    h('4c89a378040000 498b87b0000000 48898388040000')
    h('488db370040000 41b820000000')
    rel('e8','tx')
    rel('e9','poll')
    L('tx')
    h('b900001000 66bafd03')
    L('wait')
    h('ec a820'); rel('0f85','send')
    h('f390 ffc9'); rel('0f85','wait')
    rel('e9','panic')
    L('send')
    h('66baf803 ac ee 41ffc8'); rel('0f85','tx')
    h('c3')
    L('panic')
    h('48b8'); a.q(0x8000000000000015); h('49894748')
    L('fail_stop')
    h('fa 49c78780000000ffffffff 48b8'); a.raw.extend(b'PZFAIL02')
    rel('e8','trace')
    h('498b4748'); rel('e8','trace')
    h('498b4768'); rel('e8','trace')
    h('4c89f8'); rel('e8','trace')
    L('halt'); h('f4'); rel('e9','halt')
    L('trace')
    h('b908000000')
    L('byte')
    h('e6e9 48c1e808 ffc9'); rel('0f85','byte')
    h('c3')

def image():
    a=Bytes()
    firmware(a)
    resident(a)
    payload=(ROOT/'os31/payload.bin').read_bytes()
    # Share the freestanding routines inside the reviewed payload verbatim.
    while len(a.raw)%16: a.h('90')
    a.l('payload')
    for label, filename in [('dispatch','dispatch'), ('queue','schedule'), ('memory','memory')]:
        b=(ROOT/'os31'/f'{filename}.bin').read_bytes()
        assert payload.count(b)==1
        a.labels[label]=a.labels['payload']+payload.index(b)
    assert payload.count(b'PZAUTH01'+struct.pack('<II',1,2))==1
    a.labels['grants']=a.labels['payload']+payload.index(b'PZAUTH01'+struct.pack('<II',1,2))
    a.raw.extend(payload)
    data=package(a,READY,extra=0x11f00)
    return data,a.labels

def disk(efi):
    raw=make(efi)
    # Distinguish this volume from the historical R31-A snapshot.
    start=2048*512
    fat=struct.unpack_from('<I',raw,start+36)[0]
    for i in (start,start+6*512):
        raw[i+3:i+11]=b'PZOS31B '
        raw[i+67:i+82]=struct.pack('<I',0x50315a32)+b'PZOS31B    '
    root=start+(32+2*fat)*512
    assert raw[root:root+11]==b'PZOS31A    '
    raw[root:root+11]=b'PZOS31B    '
    return raw

if __name__=='__main__':
    target=Path(sys.argv[1])
    data,labels=image()
    (target/'BOOTX64.EFI').write_bytes(data)
    with (target/'project-zero-r31b.img.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:
            g.write(disk(data))
    print('EFI bytes',len(data),'report RVA',hex(labels['report']),'resident RVA',hex(labels['resident']))
