"""R31-C literal machine bytes. Python only places sections and fixes offsets."""
from pathlib import Path
import gzip, struct, sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path[:0]=[str(ROOT/'os31-boot'),str(ROOT/'os31'),str(ROOT/'os31b')]
from build import Bytes,package,align
from media import make
import importlib.util
spec=importlib.util.spec_from_file_location('r31b_layout',ROOT/'os31b/layout.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
import phys,arena
READY=b'Project Zero R31-C | resident ready | COM1 115200 8N1\r\n'
DATA_SIZE=0x131000
STATE=0x23000
PML4=0x123000
PDPT=0x124000
PD=0x125000
PT=0x129000
ARENA_PD=0x12d000
ARENA_PT=0x12e000
IDT=0x12f000
GDT=0x130000
DIAG=0x130100
VA=0x100000000

def memory_code(a, data_size=DATA_SIZE, extra_guards=()):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x).hex()
    def q(x):return struct.pack('<Q',x).hex()
    def bad(cc='85'):j('0f'+cc,'panic')
    def call(label):j('e8',label)
    def setup():
        h('498dbf'+d(STATE)+' 498db7'+d(ARENA_PT))
    def slot(i, arg, func, result=0, frame=False):
        setup()
        h('ba'+d(i))
        if frame:h('498b4e'+f'{arg:02x}')
        else:h('48b9'+q(arg))
        call(func)
        h('4883f8'+f'{result&255:02x}');bad()
        h('49ff4658')
    def fault(name, addr, err, op, fetch=False):
        if addr.startswith('rip:'):j('488d05',addr[4:])
        elif addr.startswith('frame:'):h('498b46'+addr[6:])
        elif addr.startswith('data:'):h('498d87'+d(int(addr[5:],16)))
        else:h('48b8'+q(int(addr,16)))
        h('49894630 49c74638'+d(err))
        if fetch:h('49894640')
        else:j('488d0d','fault_'+name);h('49894e40')
        j('488d0d','resume_'+name);h('49894e48 49ff4620')
        L('fault_'+name);h(op)
        j('e9','panic')
        L('resume_'+name)
        h('49837e4800');bad()
        h('498b4620 49394628');bad()

    L('memory_init')
    h('53 4154 4155 4156 4883ec08')
    j('4c8d25','imagebase')
    h('4d8db7'+d(DIAG))
    h('48b8'+b'PZMEM003'.hex()+' 498906')
    # Aligned low image, four-level paging, and NX-capable CPU.
    h('49f7c4ff0f0000');bad()
    j('488d05','image_end');h('48c1e820 4885c0');bad()
    h('b800000080 0fa2 3d01000080');bad('82')
    h('b801000080 0fa2 f7c200001000');bad('84')
    h('0f20e0 a900100200');bad()
    # Zero table pages, not the diagnostic/control record.
    h('498dbf'+d(PML4)+' 31c0 b900180000 f348ab')
    h('498d87'+d(PDPT)+' 4883c803 498987'+d(PML4))
    h('498dbf'+d(PDPT)+' 498d87'+d(PD)+' 4883c803 b904000000')
    L('pds');h('48ab 480500100000 ffc9');j('0f85','pds')
    h('498d87'+d(ARENA_PD)+' 4883c803 498987'+d(PDPT+32))
    h('498d87'+d(ARENA_PT)+' 4883c803 498987'+d(ARENA_PD))
    # Header and rdata are R/NX. Text is RX. Map only this image.
    h('4d89e5')
    L('image_loop')
    h('4c89ef 48be0100000000000080')
    h('4d39e5');j('0f84','image_page')
    j('488d05','ro_start');h('4939c5');j('0f83','image_page')
    h('be01000000')
    L('image_page');call('identity');h('4981c500100000')
    h('4d39fd');j('0f82','image_loop')
    h('4d89fd')
    L('data_loop')
    h('4c89e8 4c29f8')
    for off in (0x12000,0x22000,*extra_guards):
        h('483d'+d(off));j('0f84','data_next')
    h('4c89ef 48be0300000000000080 483d'+d(IDT));j('0f85','data_page')
    h('48ffce 48ffce')
    L('data_page');call('identity')
    L('data_next');h('4981c500100000')
    h('498d87'+d(data_size)+' 4939c5');j('0f82','data_loop')
    # Private GDT and IDT. All vectors other than controlled #PF fail stop.
    h('498d9f'+d(GDT))
    h('48b8ffff0000009baf00 48894308 48b8ffff00000093cf00 48894310')
    h('66c743201700 48895b22 66c74330ff0f 498d87'+d(IDT)+' 48894332')
    h('498dbf'+d(IDT)+' b900010000')
    L('idt_loop');j('488d05','unexpected_fault');call('gate')
    h('4883c710 ffc9');j('0f85','idt_loop')
    h('498dbf'+d(IDT+14*16));j('488d05','page_fault');call('gate')
    h('0f015320')
    h('6a08');j('488d05','reload_cs');h('50 48cb')
    L('reload_cs');h('66b81000 8ed8 8ec0 8ed0 31c0 8ee0 8ee8')
    h('0f015b30')
    # Drop inherited global translations; turn NXE and supervisor WP on.
    h('0f20e0 48257fffffff 0f22e0 b9800000c0 0f32 0d00080000 0f30')
    h('0f20c0 480d00000100 0f22c0')
    h('498d87'+d(PML4)+' 49894608 0f22d8')
    h('498dbf'+d(STATE)+' 498b7720 498b5728 498b4f38 4d89e0')
    j('4c8d0d','image_end');call('phys_init');h('4885c0');bad()
    h('498dbf'+d(STATE)+' 4c89e6');call('phys_free');h('4883f8ea');bad()
    # Allocate A, B and C. A/B stay mapped and C is returned.
    for off in (0x10,0x18,0x60):
        h('498dbf'+d(STATE));call('phys_alloc');h('4885c0');bad('84')
        h('498946'+f'{off:02x}')
    slot(0,0x10,'vm_map',frame=True)
    slot(511,0x18,'vm_map',frame=True)
    slot(1,0x10,'vm_map',-22,True)
    slot(0,0x60,'vm_map',-22,True)
    h('498dbf'+d(STATE)+' 498b7610');call('phys_free');h('4883f8ea');bad()
    slot(0,3,'vm_protect',-22)
    slot(1,1,'vm_protect',-22)
    slot(1,0,'vm_unmap',-22)
    for addr in (VA,VA+511*4096):
        h('48bf'+q(addr)+' 31c0 b900020000 f348af');bad()
    h('48b8'+q(VA)+' 48ba b878563412c30000 488910')
    fault('rw_nx',hex(VA),17,'ffe0',True)
    slot(0,2,'vm_protect')
    h('48b8'+q(VA)+' ffd0 3d78563412');bad()
    fault('rx_write',hex(VA),3,'c60090')
    slot(0,0,'vm_protect')
    fault('ro_write',hex(VA),3,'c60090')
    fault('ro_nx',hex(VA),17,'ffe0',True)
    slot(0,1,'vm_protect')
    h('48b8'+q(VA)+' c6400179')
    slot(0,2,'vm_protect')
    h('48b8'+q(VA)+' ffd0 3d79563412');bad()
    h('48b8'+q(VA+511*4096)+' 48c700ffffffff')
    slot(511,0,'vm_unmap')
    fault('unmapped',hex(VA+511*4096),0,'488b00')
    h('498dbf'+d(STATE)+' 498b7618');call('phys_free');h('4885c0');bad()
    h('498dbf'+d(STATE));call('phys_alloc');h('493b4618');bad()
    slot(511,0x18,'vm_map',frame=True)
    h('48bf'+q(VA+511*4096)+' 31c0 b900020000 f348af');bad()
    h('48b8'+q(VA+511*4096)+' 48ba'+q(0x50335a504d454d42)+' 488910')
    h('498dbf'+d(STATE)+' 498b7660');call('phys_free');h('4885c0');bad()
    h('498dbf'+d(STATE)+' 498b7660');call('phys_free');h('4883f8ea');bad()
    fault('lower_guard','data:12000',0,'488b00')
    fault('upper_guard','data:22000',0,'488b00')
    fault('null','0x0',0,'488b00')
    fault('kernel_text','rip:entry',3,'c60090')
    fault('constants','rip:message',3,'c60090')
    fault('idt','data:12f000',3,'c60090')
    fault('no_alias','frame:10',0,'488b00')
    # Fill the remaining arena, then verify, unmap and release every frame.
    h('41bc01000000')
    L('fill_arena')
    h('498dbf'+d(STATE));call('phys_alloc');h('4885c0');bad('84')
    h('4989c5');setup();h('4c89e2 4c89e9');call('vm_map');h('4885c0');bad()
    h('48b8'+q(VA)+' 4c89e1 48c1e10c 4801c8 48833800');bad()
    h('4883b8f80f000000');bad()
    h('4c8920')
    setup();h('4c89e2 31c9');call('vm_protect');h('4885c0');bad()
    h('49ff4670 41ffc4 4181fcff010000');j('0f82','fill_arena')
    h('41bc01000000')
    L('drain_arena')
    h('48b8'+q(VA)+' 4c89e1 48c1e10c 4801c8 4c3920');bad()
    setup();h('4e8b2ce6 4181e500f0ffff 4c89e2 31c9')
    call('vm_unmap');h('4885c0');bad()
    h('498dbf'+d(STATE)+' 4c89ee');call('phys_free');h('4885c0');bad()
    h('49ff4678 41ffc4 4181fcff010000');j('0f82','drain_arena')
    h('49c7465001000000 31c0 4883c408 415e 415d 415c 5b c3')
    # RDI=VA=PA, RSI=leaf flags; allocate identity PTs from reserved pool.
    L('identity')
    h('4889f8 48c1e81e 48c1e00c 498d8f'+d(PD)+' 4801c1')
    h('4889f8 48c1e815 25ff010000 488d0cc1 488b01 4885c0');j('0f85','pte')
    h('498b4668 4883f804');bad('83')
    h('49ff4668 48c1e00c 498d8407'+d(PT)+' 4883c803 488901')
    L('pte');h('482500f0ffff 4889f9 48c1e90c 81e1ff010000 488d04c8')
    h('48833800');bad()
    h('4809fe 488930 c3')
    L('gate');h('668907 66c747020800 66c74704008e 4889c2 48c1ea10 66895706 48c1ea10 895708 c7470c00000000 c3')
    L('unexpected_fault');j('e9','panic')
    L('page_fault')
    h('50 51 52 53 4156 4d8db7'+d(DIAG)+' 0f20d0 493b4630');bad()
    h('488b4c2428 493b4e38');bad()
    h('488b542430 493b5640');bad()
    h('49837e4800');bad('84')
    h('498b5e28 4883fb10');bad('83')
    h('488d1c5b 498d9cde00010000 488903 48894b08 48895310 49ff4628')
    h('498b4648 4889442430 49c7464800000000 415e 5b 5a 59 58 4883c408 48cf')
    for op in ('map','protect','unmap'):
        L('vm_'+op);h('53 4889d3');call('arena_'+op)
        h('4885c0');j('0f85','vm_'+op+'_done')
        h('48bf'+q(VA)+' 48c1e30c 4801df 0f013f')
        if op=='map':h('31c0 b900020000 f348ab')
        L('vm_'+op+'_done');h('5b c3')

def image():
    a=Bytes()
    old.firmware(a);old.resident(a,'memory_init',READY);memory_code(a)
    for prefix,component in [('phys_',phys),('arena_',arena)]:
        while len(a.raw)%16:a.h('90')
        code,labels=component.body()
        assert code==(HERE/(prefix[:-1]+'.bin')).read_bytes()
        for name,off in labels.items():a.labels[prefix+name]=0x1000+len(a.raw)+off
        a.raw.extend(code)
    payload=(ROOT/'os31/payload.bin').read_bytes()
    while len(a.raw)%16:a.h('90')
    a.l('payload')
    for label,filename in [('dispatch','dispatch'),('queue','schedule'),('memory','memory')]:
        b=(ROOT/'os31'/f'{filename}.bin').read_bytes()
        assert payload.count(b)==1
        a.labels[label]=a.labels['payload']+payload.index(b)
    a.labels['grants']=a.labels['payload']+payload.index(b'PZAUTH01'+struct.pack('<II',1,2))
    a.raw.extend(payload)
    ro=align(0x1000+len(a.raw),4096)
    data=align(ro+len(READY),4096)
    a.labels.update(imagebase=0,ro_start=ro,image_end=data+DATA_SIZE+4096)
    return package(a,READY,extra=DATA_SIZE-0x10100),a.labels

def disk(efi):
    raw=make(efi);start=2048*512
    fat=struct.unpack_from('<I',raw,start+36)[0]
    for i in (start,start+6*512):
        raw[i+3:i+11]=b'PZOS31C '
        raw[i+67:i+82]=struct.pack('<I',0x50315a33)+b'PZOS31C    '
    root=start+(32+2*fat)*512;raw[root:root+11]=b'PZOS31C    '
    return raw

if __name__=='__main__':
    target=Path(sys.argv[1]);data,labels=image()
    (target/'BOOTX64.EFI').write_bytes(data)
    with (target/'project-zero-r31c.img.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk(data))
    print('EFI bytes',len(data),'report RVA',hex(labels['report']),'root',hex(labels['memory_init']))
