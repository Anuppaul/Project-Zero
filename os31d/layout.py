"""R31-D native x86-64 image: literal bytes and explicit relocations only."""
from pathlib import Path
import sys,struct,gzip,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31c'))
spec=importlib.util.spec_from_file_location('r31c_layout',ROOT/'os31c/layout.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
from build import Bytes,package,align
import descriptors,exceptions,timer
DATA=0x14a000
GUARDS=(0x135000,0x13a000,0x13f000,0x144000,0x149000)
READY=b'Project Zero R31-D | resident ready | COM1 115200 8N1\r\n'

def init(a,post_hook=None):
    h,L,j=a.h,a.l,a.r
    def d(x):return struct.pack('<I',x).hex()
    def call(x):j('e8',x)
    def check():h('4885c0');j('0f85','panic')
    L('d_memory_init')
    h('4883ec08')
    call('memory_init');check()
    call('descriptor_init');check()
    for off in (0x131000,0x132000):
        h('498dbf'+d(off));call('seal_descriptor');check()
    call('exception_probe');check()
    call('timer_init');check()
    call('timer_probe');check()
    if post_hook:
        call(post_hook);check()
    h('31c0 4883c408 c3')
    # Resolve identity page via private PD pool; confirm supervisor RW/NX,
    # ignoring accessed/dirty bits. Clear writable and flush leaf.
    L('seal_descriptor')
    h('4889f8 48c1e81e 48c1e00c 498d8f'+d(c.PD)+' 4801c1')
    h('4889f8 48c1e815 25ff010000 488b04c1 482500f0ffff')
    h('4885c0');j('0f84','seal_reject')
    h('4889f9 48c1e90c 81e1ff010000 488d04c8')
    h('488b10 48b90100000000000080 4809f9 4883c902')
    h('4883e29f 4839ca');j('0f85','seal_reject')
    h('488320fd 0f013f 31c0 c3')
    L('seal_reject');h('48c7c0eaffffff c3')

def image():
    a=Bytes()
    c.old.firmware(a);c.old.resident(a,'d_memory_init',READY)
    init(a);c.memory_code(a,DATA,GUARDS)
    descriptors.emit(a);exceptions.emit(a);timer.emit(a)
    for prefix,component in [('phys_',c.phys),('arena_',c.arena)]:
        while len(a.raw)%16:a.h('90')
        code,labels=component.body()
        assert code==(ROOT/'os31c'/(prefix[:-1]+'.bin')).read_bytes()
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
    a.labels.update(imagebase=0,ro_start=ro,image_end=data+DATA+4096)
    return package(a,READY,extra=DATA-0x10100),a.labels

def disk(efi):
    raw=c.disk(efi);start=2048*512
    fat=struct.unpack_from('<I',raw,start+36)[0]
    for i in (start,start+6*512):
        raw[i+3:i+11]=b'PZOS31D '
        raw[i+67:i+82]=struct.pack('<I',0x50315a34)+b'PZOS31D    '
    root=start+(32+2*fat)*512;raw[root:root+11]=b'PZOS31D    '
    return raw

if __name__=='__main__':
    target=Path(sys.argv[1]);data,labels=image()
    (target/'BOOTX64.EFI').write_bytes(data)
    with (target/'project-zero-r31d.img.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk(data))
    print('EFI bytes',len(data),'report RVA',hex(labels['report']))
