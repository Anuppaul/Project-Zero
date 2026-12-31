"""R39 attachment points in the R38 image."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'os38'))
import driver38 as driver
from driver38 import board,w,f,z,d,patch
from registry_abi import WORK,C,CAP,TICK,U,q
from scene36 import LIVE
from contextlib import contextmanager
base_image=driver.image
NET=board.LIMIT
LIMIT=NET+0x3000
END=LIMIT+0x2b0000
class Validate(z.Validate):
    def h(self,s):
        if s=='41f787'+d(WORK+16)+d(~5):s='41f787'+d(WORK+16)+d(~29)
        self.a.h(s)
import secure39,dtls39,wire39

def access(a):
    h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def err(n):h('48c7c0'+d(n));j('e9','pool_return')
    # ECX=slot. A signed eligibility bit alone never activates networking.
    L('link_identity')
    h('8d41fe 83f80d');br('87','link_bad')
    h('89c8 c1e005 418b8407'+d(C+72)+'83e018 83f818');br('85','link_bad')
    h('89c8 c1e006 4983bc07'+d(CAP+32)+'01');br('85','link_bad')
    h('498b9407'+d(CAP+16)+'4885d2');br('84','link_bad')
    h('89c8 c1e008 49399407'+d(LIVE));br('85','link_bad')
    h('31c0 c3')
    L('link_bad');h('b801000000 c3')
    # Manager-only permission change on the actual foreground window.
    L('link_grant')
    h('498daf'+d(NET)+'418b8f'+d(LIVE));j('e8','link_identity')
    h('85c0');br('85','link_denied')
    h('48394d08');br('85','link_new')
    h('48395510');br('85','link_new')
    j('e8','link_wipe');err(0)
    L('link_new');h('837d0001');br('85','link_off')
    h('48837d0800');br('84','link_start')
    h('51 52');j('e8','link_wipe');h('5a 59')
    L('link_start');h('48894d08 48895510 ff4524');err(1)
    L('link_wipe')
    h('ff4528 31c0 48894508 48894510 48894518 894504 48894550 48894558 48894560 48894568')
    h('488dbd80000000 b9f0050000 f348ab 498dbf'+d(0x1a2000)+'b900040000 f348ab c3')
    L('link_reset')
    h('498daf'+d(NET)+'837d0407');br('85','link_manual')
    h('837d5c03');br('85','link_manual')
    j('e8','ip_fail')
    L('link_manual');j('e8','link_reset_card')
    h('4885c0');br('89','link_reopened')
    h('837d5000');br('84','link_off')
    j('e8','ip_fail');err(-19)
    L('link_reopened')
    h('837d5000');br('84','link_no_job')
    h('c7450401000000');err(0)
    L('link_no_job');h('c7450400000000');err(0)
    # Dispatch runs under the existing AP service ticket. The caller CR3,
    # loader receipt, capability, window generation and grant must all agree.
    L('link_api')
    h('498daf'+d(NET)+'4d396660');br('85','link_denied')
    h('4489e1');j('e8','link_identity')
    h('85c0');br('85','link_denied')
    for s in ('49395668','48394d08','48395510'):
        h(s);br('85','link_denied')
    h('49817e5801390000');br('84','link_recv')
    h('49817e5802390000');br('84','link_cancel')
    h('49817e5800390000');br('84','link_check_size')
    h('49817e5803390000');br('85','link_invalid')
    L('link_check_size')
    h('48837d5000');br('85','link_busy')
    h('48be'+q(U+0xc00)+'8b0e 8d41ff 3dff010000');br('87','link_invalid')
    h('498b4658 83e003 89455c 894d50 4883c604 488dbd80000000 f3a4 c7455800000000 837d0408');br('84','link_live')
    h('c7450401000000');err(0)
    L('link_live');h('c7450409000000');err(0)
    L('link_cancel');j('e8','link_wipe');err(0)
    L('link_recv');h('8b4d54 85c9');br('84','link_busy')
    h('4863c1 c7455400000000 85c9');br('88','pool_return')
    h('48bf'+q(U+0xc00)+'890f 4883c704 488db580020000 f3a4 50')
    h('488dbd80020000 31c0 b940000000 f348ab 58');j('e9','pool_return')
    L('link_busy');err(-11)
    L('link_invalid');err(-22)
    L('link_denied');h('ff4520');err(-13)
    L('link_off');err(-19)

class Routes(driver.Routes):
    def l(self,n):
        if n=='desktop_file':
            self.a.l(n)
            for k,name in ((7,'link_grant'),(8,'link_reset')):
                self.a.h('83bdd8000000%02x'%k);self.a.r('0f84',name)
            self.a.h('83bdd800000000');self.a.r('0f85','peripheral_action')
            return
        super().l(n)
        if n=='app_notification':
            self.a.h('49817e5800390000');self.a.r('0f83','link_api')

@contextmanager
def desktop():
    # Add two manager commands only while the launcher owns the keyboard.
    ui=driver.ui38
    original,previous=ui.extra,ui.install
    def extra(a):
        class Bind(z.g.Layer):
            def l(self,n):
                self.a.l(n)
                if n!='devices38':return
                h,j=self.a.h,self.a.r
                h('4183fd01');j('0f85','storage_keys')
                for key,op in ((60,7),(61,8)):
                    h('4183fc%02x'%key);j('0f85','second'+str(op))
                    h('c785d8000000'+d(op)+'6a1059 6a015a 6a3e58cd80 c785d800000000000000 4885c0')
                    j('0f88','refused39')
                    if op==7:j('0f84','revoked39')
                    j('e9','allowed39' if op==7 else 'reset39')
                    self.a.l('second'+str(op))
                self.a.l('storage_keys')
        original(Bind(a))
        for n,s in [('allowed','Network allowed / F6 send'),('revoked','Network revoked'),
                    ('refused','Network unavailable or denied'),('reset','Network controller reset')]:
            a.l(n+'39');a.r('488d35',n+'_msg');a.r('e8','notify');a.r('e9','refresh')
            a.l(n+'_msg');a.raw.extend(s.encode().ljust(32,b'\0'))
    @contextmanager
    def install(mod):
        with previous(mod):
            old=mod.shell37.panel
            def panel(i):
                raw=bytearray(old(i).replace(b'Native  R38',b'Native  R39'))
                if i==1:raw[1360:1408]=b'F2 focus network on/off  F3 reset net  Esc back'.ljust(48,b'\0')
                return bytes(raw)
            with patch.object(mod.shell37,'panel',panel):yield
    with patch.object(ui,'extra',extra),patch.object(ui,'install',install):yield

def build(mod,config,key,mode=w.MODE,fault=False):
    if len(config)!=24:raise ValueError('invalid network profile')
    if len(key)!=16 or not any(key):raise ValueError('provide a fresh 128-bit PSK')
    previous=board.emit
    def layer(a):
        class Attach(z.g.Layer):
            def l(self,n):
                self.a.l(n)
                if n=='board_poll':self.a.r('e8','link_poll')
        previous(Attach(a))
        access(a);wire39.emit(a,NET,config);dtls39.emit(a,key);secure39.emit(a)
    with patch.object(board,'LIMIT',LIMIT),patch.object(board,'END38',END),patch.object(board,'emit',layer), \
         patch.object(driver,'Routes',Routes),patch.object(z,'Validate',Validate),patch.object(f.k.netservice,'emit',wire39.bootstrap):
        return base_image(mod,mode,fault)

def image(mod,config,key,mode=w.MODE,fault=False):
    with desktop():return build(mod,config,key,mode,fault)

def template(img,labels,config,key):
    """External evidence. Omit exactly the per-VM profile and the private PSK."""
    data=bytearray(img)
    for pos,value in [(labels['ip_configuration'],config),(labels['dtls_psk']+20,key)]:
        i=pos-0xc00
        assert data[i:i+len(value)]==value
        data[i:i+len(value)]=bytes(len(value))
    assert key not in data
    return bytes(data)
