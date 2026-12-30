"""R31-E native task image: literal x86-64 plus external byte placement."""
from pathlib import Path
import sys,struct,gzip,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31d'))
spec=importlib.util.spec_from_file_location('r31d_layout',ROOT/'os31d/layout.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
c=d.c
sys.path.insert(0,str(HERE))
from build import Bytes,package,align
import address_spaces,scheduler,users
DATA=0x18c000
READY=b'Project Zero R31-E | resident ready | COM1 115200 8N1\r\n'
VA=0x8000000000
CONTROL=0x14a000
TASKS=0x14b000

def session(a):
    h,L,j=a.h,a.l,a.r
    def u(x):return struct.pack('<I',x).hex()
    def q(x):return struct.pack('<Q',x).hex()
    def call(x):j('e8',x);h('4885c0');j('0f85','panic')
    def expect(off,val):
        h('4983bf'+u(off)+f'{val:02x}');j('0f85','panic')
    L('task_session')
    h('4883ec08')
    call('task_spaces_init');call('task_run')
    # Native ready admission: all ten tasks retired, two clean, eight
    # faulted, normal workers genuinely preempted and explicitly yielded.
    expect(CONTROL+8,0)
    expect(CONTROL+0x30,2);expect(CONTROL+0x38,8)
    expect(CONTROL+0x50,2);expect(CONTROL+0x60,2)
    for i in (0,1):
        off=TASKS+i*0x100
        expect(off,3);expect(off+0x28,1)
        h('4983bf'+u(off+0x18)+'00');j('0f84','panic')
    for i,vec,err,cr2 in [(2,14,5,None),(3,14,6,VA+0x2ff8),(4,14,7,VA),(5,14,21,VA+0x1080),(6,13,0,0),(7,6,0,0),(8,7,0,0),(9,13,0,0)]:
        off=TASKS+i*0x100
        expect(off,4);expect(off+0x30,vec);expect(off+0x38,err)
        if cr2 is None:h('4c89f8')
        else:h('48b8'+q(cr2))
        h('493b87'+u(off+0x48));j('0f85','panic')
    h('31c0 4883c408 c3')

def image():
    a=Bytes()
    c.old.firmware(a);c.old.resident(a,'d_memory_init',READY)
    d.init(a,'task_session');c.memory_code(a,DATA,d.GUARDS)
    d.descriptors.emit(a,user=True);d.exceptions.emit(a,user=True);d.timer.emit(a,irq0_hook='task_irq0')
    session(a);address_spaces.emit(a);scheduler.emit(a)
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
    users.emit(a)
    ro=align(0x1000+len(a.raw),4096)
    data=align(ro+len(READY),4096)
    a.labels.update(imagebase=0,ro_start=ro,image_end=data+DATA+4096)
    return package(a,READY,extra=DATA-0x10100),a.labels

def disk(efi):
    raw=d.disk(efi);start=2048*512
    fat=struct.unpack_from('<I',raw,start+36)[0]
    for i in (start,start+6*512):
        raw[i+3:i+11]=b'PZOS31E '
        raw[i+67:i+82]=struct.pack('<I',0x50315a35)+b'PZOS31E    '
    root=start+(32+2*fat)*512;raw[root:root+11]=b'PZOS31E    '
    return raw

if __name__=='__main__':
    target=Path(sys.argv[1]);data,labels=image()
    (target/'BOOTX64.EFI').write_bytes(data)
    with (target/'project-zero-r31e.img.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk(data))
    print('EFI bytes',len(data),'report RVA',hex(labels['report']))
