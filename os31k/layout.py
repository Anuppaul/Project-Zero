"""R31-K native device image: literal x86-64 plus external byte placement."""
from pathlib import Path
import sys,struct,gzip,importlib.util
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31d'))
spec=importlib.util.spec_from_file_location('r31d_layout',ROOT/'os31d/layout.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
c=d.c
sys.path.insert(0,str(ROOT/'os31e'))
sys.path.insert(0,str(ROOT/'os31f'))
sys.path.insert(0,str(ROOT/'os31g'))
sys.path.insert(0,str(ROOT/'os31h'))
sys.path.insert(0,str(ROOT/'os31i'))
sys.path.insert(0,str(ROOT/'os31j'))
sys.path.insert(0,str(HERE))
from build import Bytes,align
from pe_package import package
from j_media import make
import address_spaces,scheduler,users,ipc
import discovery,block,console,resident,transaction,namespace,probe,netdev,netservice
import display,window,text_assets
import loader,app_scheduler,apps
DATA=0x38d000
READY=b'Project Zero R31-K | resident ready | COM1 115200 8N1\r\n'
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
    call('task_spaces_init')
    # Task 9 receives only a scalar port for a real IOPL0 refusal test.
    h('b8ce010000 49898710a01800')
    call('ipc_init');call('task_run');call('ipc_verify')
    # Native readiness admission: task retirement, exact success witnesses,
    # and genuine hardware failures (a UD2 assertion failure is not enough).
    expect(CONTROL+8,0)
    expect(CONTROL+0x30,2);expect(CONTROL+0x38,8)
    for i in range(3):
        off=0x150000+i*0x6000+0x4000+0x18
        h('48b8'+f'PZIPC{i}OK'.encode().hex())
        h('493b87'+u(off));j('0f85','panic')
    for i in (0,1):
        expect(TASKS+i*0x100,3)
    for i,vec,err,cr2 in [(2,14,5,None),(3,14,6,VA+0x2ff8),(4,14,7,VA),(5,14,21,VA+0x1080),(6,13,0,0),(7,6,0,0),(8,7,0,0),(9,13,0,0)]:
        off=TASKS+i*0x100
        expect(off,4);expect(off+0x30,vec);expect(off+0x38,err)
        if cr2 is None:h('498d87'+u(0x1b0000))
        else:h('48b8'+q(cr2))
        h('493b87'+u(off+0x48));j('0f85','panic')
    h('31c0 4883c408 c3')

def gui(a):
    h,L,j=a.h,a.l,a.r
    L('gui_init')
    h('4883ec08 4983bf08601a0001');j('0f85','gui_ok')
    j('e8','text_init');h('4885c0');j('0f85','gui_done')
    j('e8','wm_init');h('4885c0');j('0f85','gui_done')
    j('e9','gui_render')
    L('gui_input')
    h('4883ec08 4983bf08601a0001');j('0f85','gui_ok')
    j('e8','wm_input');h('4885c0');j('0f88','gui_done');j('0f84','gui_ok')
    L('gui_render')
    j('e8','wm_render');h('4885c0');j('0f85','gui_done')
    j('e8','app_summary_draw');h('4885c0');j('0f85','gui_done')
    j('e8','display_present');j('e9','gui_done')
    L('gui_ok');h('31c0')
    L('gui_done');h('4883c408 c3')

class LegacyLabels:
    # Change only shared interrupt entry names; all previous scheduling bytes
    # and exact record offsets otherwise remain untouched.
    names={'task_irq0','task_syscall','task_fault'}
    def __init__(self,a):self.a=a
    def __getattr__(self,name):return getattr(self.a,name)
    def l(self,name):self.a.l('legacy_'+name if name in self.names else name)
    def r(self,op,name):self.a.r(op,'legacy_'+name if name in self.names else name)

def route(a):
    h,L,j=a.h,a.l,a.r
    for name in ('task_irq0','task_syscall','task_fault'):
        L(name)
        # Saved interrupt frame is unchanged, as are all interrupted GPRs.
        # RFLAGS belongs to CPU frame, not transient router flags.
        h('50');j('488d05','report')
        h('4883b80830370001 58')
        j('0f84','app_'+name);j('e9','legacy_'+name)

def app_session(a):
    h,L,j=a.h,a.l,a.r
    L('app_session');h('4883ec08')
    for name in ('loader_init','app_service_init'):
        j('e8',name);h('4885c0');j('0f85','panic')
    L('apps_admitted')
    j('e8','app_task_run');h('4885c0');j('0f85','panic')
    L('apps_retired')
    j('e8','loader_cleanup');h('4885c0');j('0f85','panic')
    L('apps_cleaned');h('31c0 4883c408 c3')
    # Select only an immutable summary bounded to 0..3 admissions/completions.
    # RAX = count*4+completed, RSI = immutable ten-byte status string.
    L('app_summary_select')
    h('498b8710a03800 4885c0');j('0f84','app_no_summary')
    h('4883f803');j('0f87','app_summary_bad')
    h('498b9730303700 4839c2');j('0f87','app_summary_bad')
    h('488d0482 486bc00a');j('488d35','app_status_strings');h('4801c6 b801000000 c3')
    L('app_no_summary');h('31c0 c3')
    L('app_summary_bad');h('48c7c0eaffffff c3')
    L('app_summary_serial');h('4883ec08');j('e8','app_summary_select')
    h('4883f801');j('0f85','app_summary_exit')
    h('41b80a000000');j('e8','console_tx');j('e9','app_summary_exit')
    L('app_summary_draw');h('4883ec08');j('e8','app_summary_select')
    h('4883f801');j('0f85','app_summary_exit')
    # Header summary at x=288, y=4, 166x48, bounded beside desktop label.
    h('b820010000 ba04000000 b908000000 41b8a6000000 41b9adc75800 41ba432f1900 41bb30000000')
    j('e8','text_draw')
    L('app_summary_exit');h('4883c408 c3')

def window_sources(a,base):
    blob=bytearray(window.rodata(a,base))
    a.labels['app_status_strings']=base+len(blob)
    # All strings exactly 10 bytes including CRLF; display reads 8.
    for admitted in range(4):
        for completed in range(4):
            blob.extend(f'Apps {completed}/{admitted}\r\n'.encode())
    return bytes(blob)

def image(workload=False,app2_mode="fault"):
    a=Bytes()
    c.old.firmware(a);resident.emit(a,'d_memory_init',READY)
    d.init(a,'device_session');c.memory_code(a,DATA,d.GUARDS+(0x2dc000,0x35d000))
    d.descriptors.emit(a,user=True);d.exceptions.emit(a,user=True);d.timer.emit(a,irq0_hook='task_irq0')
    session(a);address_spaces.emit(a);scheduler.emit(LegacyLabels(a));ipc.emit(a)
    route(a);app_session(a);loader.emit(a);app_scheduler.emit(a);apps.emit(a)
    # Privileged device admission and exercise, before native ready.
    a.l('device_session');a.h('4883ec08')
    a.r('e8','dev_discover');a.h('4885c0');a.r('0f85','panic')
    a.r('e8','net_init') # network admission failure degrades to offline; storage/console remain live
    a.l('net_initialized')
    a.r('e8','display_init')
    stages=('svc_init','task_session','blk_init','fs_mount')+ (('fs_probe',) if workload else ()) + ('console_init','app_session','app_summary_serial','gui_init')
    for label in stages:
        a.r('e8',label);a.h('4885c0');a.r('0f85','panic')
        if label=='fs_mount':a.l('fs_mounted')
        if label=='fs_probe' or (label=='fs_mount' and not workload):a.l('fs_ready')
    a.h('31c0 4883c408 c3')
    discovery.emit(a);block.emit(a);transaction.emit(a);namespace.emit(a);probe.emit(a);netdev.emit(a);netservice.emit(a);console.emit(a)
    gui(a);display.emit(a);window.emit(a);text_assets.emit(a)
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
    ro_blob=text_assets.rodata(a,READY,ro,window_sources)
    ro_blob+=apps.rodata(a,ro+len(ro_blob),mode=app2_mode)
    data=align(ro+len(ro_blob),4096)
    a.labels.update(imagebase=0,ro_start=ro,image_end=data+DATA+4096)
    return package(a,ro_blob,extra=DATA-0x10100),a.labels

def disk(efi):
    raw=make(efi);start=2048*512
    fat=struct.unpack_from('<I',raw,start+36)[0]
    for i in (start,start+6*512):
        raw[i+3:i+11]=b'PZOS31K '
        raw[i+67:i+82]=struct.pack('<I',0x50315a3b)+b'PZOS31K    '
    root=start+(32+2*fat)*512;raw[root:root+11]=b'PZOS31K    '
    return raw

if __name__=='__main__':
    import argparse
    cli=argparse.ArgumentParser(description='R31-K literal-byte EFI and disk placement')
    cli.add_argument('target',type=Path)
    cli.add_argument('--lab',action='store_true',help='run prior scripted filesystem acceptance workload')
    cli.add_argument('--app2-mode',choices=('fault','budget','calls'),default='fault',help='separate test-only budget image')
    args=cli.parse_args();data,labels=image(workload=args.lab,app2_mode=args.app2_mode)
    suffix=('-lab' if args.lab else '')+('-timeout' if args.app2_mode=='budget' else '-calls' if args.app2_mode=='calls' else '')
    (args.target/f'BOOTX64{suffix}.EFI').write_bytes(data)
    with (args.target/f'project-zero-r31k{suffix}.img.gz').open('wb') as f:
        with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk(data))
    print('EFI bytes',len(data),'report RVA',hex(labels['report']))
