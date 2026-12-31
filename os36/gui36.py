"""Place R36 resident, capability routes and pinned service into the R34 EFI."""
from pathlib import Path
from unittest.mock import patch
import sys,struct
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os34'))
import runtime as base
g=base.g
f=g.f
from registry_abi import d,q,WORK
import records,pe36,controls,scene36 as scene,paint36 as render

old_boot=f.boot_packages
def boot(mode):
    worker,manager=old_boot(mode)
    worker=bytearray(worker)
    start=worker.index(bytes.fromhex('48ffc3 48ff4740'))-32
    worker[32+start:37+start]=bytes([233])+struct.pack('<i',256-start-5)
    return [bytes(worker),manager]

class Loader(g.Layer):
    copied=False
    def h(self,s):
        self.a.h(s)
        if s=='498b4d10 f3a4' and not self.copied:
            self.copied=True
            # Still supervisor RW/NX, immediately before sealing slot zero.
            self.a.h('498dbc2400610000');self.a.r('488d35','ui_worker')
            self.a.h('b9'+d(self.length)+'f3a4')
    def l(self,n):
        self.a.l(n)
        if n=='loader_after_publish_0':
            # Slot-zero private PT only. The client PTs never contain these leaves.
            self.a.h('498d87'+d(scene.SNAP)+'48ba0500000000000080 4809d0 4989842420300000')
            self.a.h('498d87'+d(scene.BACK)+'48ba0700000000000080 4809d0 498dbc2480300000 b92c010000')
            self.a.l('ui_map');self.a.h('48ab 480500100000 ffc9');self.a.r('0f85','ui_map')
            records.mappings(self.a)

class Runtime(g.Layer):
    def h(self,s):
        if s=='49837e5023':
            self.a.h('49837e5030');self.a.r('0f83','ui_dispatch')
        self.a.h(s)
    def r(self,op,n):
        if n=='reg_step':self.a.r('e8','ui_recover')
        self.a.r(op,n)
class Core(g.Layer):
    def l(self,n):
        self.a.l(n)
        if n=='mp_finish':self.a.r('e8','ui_gc')
class Validate(g.Layer):
    def h(self,s):
        if s=='41f787'+d(WORK+16)+d(~5):s='41f787'+d(WORK+16)+d(~13)
        self.a.h(s)
class Calls(g.Layer):
    def h(self,s):
        if s=='4983be500000002f':s='4983be500000003a'
        self.a.h(s)
def assets(a):
    a.raw.extend(b'\xcc'*(-len(a.raw)%4096))
    a.l('sdk_controls')
    a.raw.extend(controls.body(f.k.Bytes).ljust(4096,b'\xcc'))
    a.l('sdk_pic')
    a.labels['sdk_breaks']=a.labels['sdk_pic']+records.OFF[135]
    a.raw.extend(records.CODE)
def rodata(a,ready,ro,window):
    blob=bytearray(ready)
    blob.extend(window(a,ro+len(blob)))
    blob.extend(bytes(-(ro+len(blob))%4096))
    a.labels['sdk_ro']=ro+len(blob)
    a.labels['sdk_properties']=a.labels['sdk_ro']+records.OFF[133]
    blob.extend(records.RO)
    return bytes(blob)

def image(mod,mode='reboot',fault=False):
    worker=render.worker(f.k.Bytes,fault)
    loader,rt,core,reg,sch=f.registry_loader.emit,f.registry_runtime.emit,g.emit,f.registry.emit,g.scheduler_g.emit
    def pinned(a):
        layer=Loader(a);layer.length=len(worker);loader(layer)
        assert layer.copied
        a.l('ui_worker');a.raw.extend(worker)
    mem,session=f.k.c.memory_code,f.session
    def serial(a):
        session(a)
        # Omit retired R31-J direct-summary renderer. Keep serial reports.
        start=a.labels.pop('app_summary_draw')-4096
        stop=a.labels['app_summary_exit']-4096
        assert stop==len(a.raw)-5
        del a.raw[start:stop]
        a.fix[:]=[(off,label) for off,label in a.fix if off<start]
        a.labels['app_summary_exit']=4096+start
    with patch.object(f,'session',serial),patch.object(f.k.c,'memory_code',lambda a,size,guards:mem(a,records.MAPPED,guards)), \
         patch.object(g.pack_g,'package',pe36.package),patch.object(f.k.window,'emit',lambda a:None), \
         patch.object(f.k.text_assets,'emit',assets),patch.object(f.k.text_assets,'rodata',rodata), \
         patch.object(f,'boot_packages',boot),patch.object(f.registry_loader,'emit',pinned), \
         patch.object(base,'END',scene.END),patch.object(f.registry_runtime,'emit',lambda a:rt(Runtime(a))), \
         patch.object(g,'emit',lambda a:core(Core(a))),patch.object(f.registry,'emit',lambda a,m:reg(Validate(a),m)), \
         patch.object(g.scheduler_g,'emit',lambda a:sch(Calls(a))),patch.object(f.k,'gui',lambda a:scene.emit(a,fault=='burst')):
        raw,l=base.image(mod,mode)
    assert raw.count(worker)==1 and raw.count(bytes.fromhex('4983be500000003a'))==1
    return raw,l

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser()
    cli.add_argument('--modulus',type=Path,required=True)
    cli.add_argument('--mode',choices=f.MODES,default='reboot')
    cli.add_argument('--output',type=Path,required=True)
    opt=cli.parse_args()
    data,_=image(opt.modulus.read_bytes(),opt.mode)
    with opt.output.open('xb') as out:out.write(data)
    print(len(data),hashlib.sha256(data).hexdigest())
