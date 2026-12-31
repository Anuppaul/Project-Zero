"""Stage zero only. Attach the native linker and its placement records to R41."""
from abi42 import *
import device42,link42
import pe36
from types import SimpleNamespace
# Stage zero has an empty shortcut. Subsequent generations emit their own routine.
def shell42(a):
    h,L,j=a.h,a.l,a.r
    def br(c,n):j('0f'+c,n)
    L('db_keys')
    h('4183fd01');br('85','db_passthrough')
    h('4183fc42');br('85','db_select')
    j('e8','db_shortcut');h('85db');br('84','db_noapp');j('e9','launch')
    L('db_select');h('4183fc3f');br('82','db_passthrough')
    h('4183fc41');br('87','db_passthrough')
    j('e8','selected');h('31c0 81fb00010000');br('82','db_key_op')
    h('81fb20010000');br('83','db_key_op')
    h('8b849d00050000')
    L('db_key_op');h('8985080e0000 418d4424d2 8985d8000000 6a1059 6a015a 6a3e58cd80')
    h('c785d800000000000000 4885c0');br('88','db_refused')
    h('4183fc3f');br('84','db_ready');j('e9','db_cancelled')
    for label,msg in [('ready','Verified / F6 install + reboot'),('cancelled','Build discarded'),
        ('refused','Build refused / check selection'),('noapp','Build a shortcut with F5')]:
        L('db_'+label);j('488d35','db_text_'+label);j('e8','notify');j('e9','refresh')
        L('db_text_'+label);a.raw.extend(msg.encode().ljust(32,b'\0'))
    L('db_shortcut');a.raw.extend(bytes.fromhex('31dbc3').ljust(48,b'\xcc'))

@contextmanager
def layer():
    original=display.desktop
    class Route(display.Routes):
        def l(self,name):
            if name=='desktop_file':
                self.a.l(name)
                self.a.h('83bdd800000011');self.a.r('0f83','db_request')
                self.a.h('83bdd80000000e');self.a.r('0f83','gpu_action')
                for op,n in ((7,'link_grant'),(8,'link_reset')):
                    self.a.h('83bdd8000000%02x'%op);self.a.r('0f84',n)
                self.a.h('83bdd800000000');self.a.r('0f85','peripheral_action')
            else:super().l(name)
    class Step(market.store.Registry):
        def h(self,s):
            if s=='4983bf'+d(PENDING)+'02':
                self.a.h('4983bf'+d(PENDING)+'09');self.a.r('0f83','db_step')
            super().h(s)
    @contextmanager
    def desktop():
        with original():
            ui=net.driver.ui38;old=ui.install
            @contextmanager
            def install(mod):
                with old(mod):
                    prev=mod.shell37.body;panel=mod.shell37.panel
                    def body(Bytes):
                        class Manager(Bytes):
                            def h(self,s):
                                super().h(s)
                                if s=='48ff85c0000000':
                                    self.r('e9','db_keys');self.l('db_passthrough')
                            def finish(self):
                                shell42(self)
                                return super().finish()
                        return prev(Manager)
                    def draw(i):
                        raw=bytearray(panel(i).replace(b'Native  R41',b'Native  R42'))
                        if i==1:
                            raw[1168:1168+12]=b'R42 Gen 0000'
                            raw[1360:1408]=b'F4 Apps  F5 Build  F6 Install  F7 Undo  F8 Run  '
                        assert len(raw)==2048
                        return bytes(raw)
                    with patch.object(mod.shell37,'body',body),patch.object(mod.shell37,'panel',draw):yield
            with patch.object(ui,'install',install):yield
    oldgpu=gpu.emit
    def modules(a):
        a.raw.extend(b'\xcc'*(-len(a.raw)%4096))
        base=len(a.raw)
        oldgpu(a)
        assert len(a.raw)-base<=4096
        a.raw.extend(b'\xcc'*(base+4096-len(a.raw)))
        device42.emit(a)
        assert len(a.raw)-base<=8192
        a.raw.extend(b'\xcc'*(base+8192-len(a.raw)))
        a.l('db_plan');a.raw.extend(bytes(64))
        link42.emit(a)
        a.l('db_end')
    mem=f.k.c.memory_code
    class Tables(z.g.Layer):
        def h(self,s):
            if s=='498b4668 4883f804':s='498b4668 4883f806'
            self.a.h(s)
    pack=pe36.package;oldend=gpu.END
    def seed(a,ro,extra):
        assert extra==END-0x10100
        assert len(a.raw)%4096==0 and len(ro)%8==0
        l=a.labels
        assert l['ro_start']==len(a.raw)+4096
        rolen=len(ro)+8*len(a.fix)
        data=(l['ro_start']+rolen+4095)&-4096
        l.update(report=data,anchor=data+96,map=data+256,message=l['ro_start'],image_end=data+END+4096)
        directory=b''.join(struct.pack('<II',off+4096,l[target]) for off,target in a.fix)
        assert len(directory)<=65536
        pos=a.raw.index(bytes.fromhex('31dbc3')+b'\xcc'*45,l['desktop_code']-4096)
        stamp=a.raw.index(b'R42 Gen 0000',l['desktop_code']-4096)+8
        struct.pack_into('<8s10I',a.raw,l['db_plan']-4096,b'PZLINK42',0,0,len(a.raw),rolen,
            l['display_init'],len(a.fix),4096+pos,4096+stamp,l['ro_start']+len(ro),END)
        raw=bytearray(pack(a,ro+directory,oldend-0x10100))
        for off,v in [(12,END-256),(56,l['image_end']),(152,data+END),(328,END),(372,data+END)]:
            struct.pack_into('<I',raw,152+off,v)
        assert len(raw)<=BANK-512
        return bytes(raw)
    with patch.object(display,'Routes',Route),patch.object(display,'desktop',desktop), \
         patch.object(market.store,'Registry',Step),patch.object(gpu,'emit',modules), \
         patch.object(gpu,'LIMIT',LIMIT),patch.object(gpu,'END',END), \
         patch.object(f.k.c,'PT',TABLES),patch.object(f.k.c,'memory_code',lambda a,size,g:mem(Tables(a),size,g)), \
         patch.object(f.registry_loader,'PT',TABLES),patch.object(f.registry_loader,'PT_END',TABLES+6*4096),patch.object(pe36,'package',seed):
        yield

def image(mod,cfg,key):
    with layer():return display.image(mod,cfg,key)
