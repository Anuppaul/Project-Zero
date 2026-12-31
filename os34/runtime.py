"""R34 x86-64 resident additions. Only literal byte placement and relocation here."""
from pathlib import Path
import sys
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os33g'))
import native as g
from registry_abi import C,d
FX=g.EXTENT
CLEAN=FX+16*512
CONTROL=FX+0x3000
END=CONTROL+0x1000
# CONTROL qwords: last mask, placement passes, transfers, scrubs, then
# eight byte-sized CPU loads and per-slot counters.
LOAD=CONTROL+32
MOVES=CONTROL+0x80
VISITS=CONTROL+0x100
SAVES=CONTROL+0x180
RESTORES=CONTROL+0x200
OWN=g.MP+160

class Cores(g.Layer):
    def l(self,name):
        if name=='mp_idle':self.a.r('e8','fx_enable')
        self.a.l(name)
        if name=='mp_online':
            self.a.r('e8','fx_enable')
            self.a.r('e8','balance')
        if name=='mp_finish':self.a.r('e8','balance')

class Scheduler(g.Layer):
    def l(self,name):
        self.a.l(name)
        if name=='mp_user_stack':self.a.r('e8','fx_enter')
    def h(self,code):
        if code=='4889e6 498dbe'+d(0x50)+' b90f000000 f348a5':
            self.a.r('e8','fx_leave')
        self.a.h(code)

def image(mod,mode='install'):
    mp=g.emit
    sched=g.scheduler_g.emit
    def core(a):
        mp(Cores(a))
        emit(a)
    with patch.object(g,'emit',core),patch.object(g,'EXTENT',END), \
         patch.object(g.scheduler_g,'emit',lambda a:sched(Scheduler(a))):
        raw,l=g.image(mod,mode)
    for name,count in [('fx_enable',2),('balance',2),('fx_enter',1),('fx_leave',1)]:
        assert sum(raw[off:off+1]==b'\xe8' and int.from_bytes(raw[off+1:off+5],'little',signed=True)==l[name]-(off+0xc00+5)
                   for off in range(1024,1024+l[name]) if raw[off]==232)==count,name
    return raw,l

def emit(a):
    h,L,j=a.h,a.l,a.r
    def br(cc,n='panic'):j('0f'+cc,n)
    def jump(n):j('e9',n)
    def inc(offset):h('49ff87'+d(offset));br('84')
    def addslot(offset):h('49ff84d7'+d(offset));br('84')
    def reset(off):h('6641c787'+d(off)+'7f03 41c787'+d(off+24)+d(0x1f80))
    # Legacy tasks finish before OSFXSR is admitted to the application pool.
    # No OSXSAVE or FSGSBASE. Require x87, FXSR, SSE and SSE2 on every CPU.
    L('fx_enable')
    h('50 53 51 52 b801000000 0fa2 81e201000007 81fa01000007');br('85')
    h('0f20e0 4825fffff8ff 480d00060000 0f22e0')
    h('0f20c0 4883e0f3 4883c822 0f22c0')
    # BSP writes a clean image exactly once. APs stay in integer-only idle
    # until the first dispatch after the bootstrap rendezvous.
    h('b80000e0fe 83782000');br('85','fx_enabled')
    reset(CLEAN)
    L('fx_enabled');h('5a 59 5b 58 c3')
    # RBX hardware-local control, R14 current task, R15 trusted base.
    # FXSAVE64/FXRSTOR64 use REX.W, retaining full x87 pointers and 16 XMMs.
    def address():
        h('488b5310 4883fa10');br('83')
        h('410fb68417'+d(OWN)+'3b83a8000000');br('85')
        h('4889d0 48c1e009 498d8407'+d(FX))
    L('fx_enter');address()
    addslot(RESTORES)
    h('488b8ba8000000 490fab8cd7'+d(VISITS))
    h('0f06 480fae08 c3')
    L('fx_leave');address()
    h('480fae00 490fae8f'+d(CLEAN))
    addslot(SAVES)
    h('0f20c0 4883c808 0f22c0 c3')

    # BSP only. No service ticket held. All APs have restored the resident
    # root. Repack only on admission-mask changes to avoid needless migration.
    L('balance')
    h('9c fa fc 50 51 52 53 56 57 4150 4151 4152 4153')
    h('458b87'+d(C+8)+'458b8f'+d(CONTROL)+'4539c8');br('84','plan_end')
    h('4181f8ffff0000');br('87')
    inc(CONTROL+8)
    h('49c787'+d(LOAD)+d(0)+'31d2')
    L('plan_slot')
    # R8D new mask, R9D prior mask, EDX slot. A change of lifetime
    # invalidates all saved register bytes before a successor is admitted.
    h('4489c0 4431c8 0fa3d0');br('83','plan_keep')
    h('89d0 c1e009 498dbc07'+d(FX)+'31c0 b940000000 f348ab')
    for off in (VISITS,SAVES,RESTORES):h('49c784d7'+d(off)+d(0))
    h('410fa3d0');br('82','plan_new')
    inc(CONTROL+24)
    h('41c68417'+d(OWN)+'ff');jump('plan_next')
    L('plan_new')
    h('66c78700feffff7f03 c78718feffff801f0000')
    L('plan_keep')
    h('410fa3d0');br('83','plan_inactive')
    # Services 0 and 1 stay on BSP. For each app choose minimum load,
    # with the lowest CPU ID as the deterministic tie break.
    h('31db 83fa02');br('82','plan_place')
    h('b901000000')
    L('plan_find')
    h('413b8f'+d(g.MP));br('83','plan_place')
    h('418a840f'+d(LOAD)+'413a841f'+d(LOAD)+'0f42d9 ffc1');jump('plan_find')
    L('plan_place')
    h('41fe841f'+d(LOAD)+'410fa3d1');br('83','plan_set')
    h('41389c17'+d(OWN));br('84','plan_set')
    inc(CONTROL+16);addslot(MOVES)
    L('plan_set');h('41889c17'+d(OWN));jump('plan_next')
    L('plan_inactive');h('41c68417'+d(OWN)+'ff')
    L('plan_next');h('ffc2 83fa10');br('82','plan_slot')
    h('4d8987'+d(CONTROL))
    L('plan_end');h('415b 415a 4159 4158 5f 5e 5b 5a 59 58 9d c3')

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser(description='Place R34 resident and boot records')
    cli.add_argument('--modulus',type=Path,required=True)
    cli.add_argument('--mode',choices=g.f.MODES,default='reboot')
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    modulus=args.modulus.read_bytes()
    if len(modulus)!=256:cli.error('Expected a 256-byte little-endian public modulus')
    raw,_=image(modulus,args.mode)
    with args.output.open('xb') as out:out.write(raw)
    print(len(raw),hashlib.sha256(raw).hexdigest())
