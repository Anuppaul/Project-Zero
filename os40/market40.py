"""Native desktop controls for distribution media and installed applications."""
import store40 as store
from store40 import net,w,patch,d,q,U,VA,f,z
import panels as p
from contextlib import contextmanager
# Manager private page. The authenticated reply lives at b40..b7f.
# e0 absolute index, e4 source, e8 last result, ec confirmation selector.
def panel():
    r=bytearray(p.panel(1))
    def row(i,*fields):r[i*64:i*64+64]=p.row(*fields)
    row(11,44,66,128,44,0x12283f,p.MINT,'APPS',True)
    for i,text in enumerate(['M   Media','I   Installed','Up / Down','V   Verify','Esc   Back']):
        row(12+i,44,116+39*i,126,34,0x12283f,p.MUTED,text)
    row(18,44,399,125,22,0x12283f,p.MUTED,'Native  R40')
    row(19,194,64,384,42,p.PANEL,p.INK,'Packages',True)
    row(20,198,111,382,29,p.DARK,p.MINT,'Media       Slot ')
    row(21,194,398,400,32,p.PANEL,p.MUTED,'Enter  Install or update     I  Installed')
    for i,s in enumerate(['Application','Identity','Version','Publisher key','Rights','Version floor']):
        row(22+i,198,151+35*i,382,31,0x203c55 if not i%2 else p.PANEL,p.INK,s)
    return bytes(r)

def emit(a):
    h,L,j=a.h,a.l,a.r
    def br(cc,n):j('0f'+cc,n)
    def go(n):j('e9',n)
    def call(n):j('e8',n)
    def imm(off,v):h('c785'+d(off)+d(v))
    def key(scan,dest):h('4181fc'+d(scan));br('84',dest)
    def invoke():h('6a1059 6a015a 6a3e58 cd80 c785d800000000000000')
    def msg(label,s):
        L(label);j('488d35',label+'_txt');call('notify');go('market_exit')
        L(label+'_txt');a.raw.extend(s.encode().ljust(32,b'\0'))
    texts=[]
    def where(i,dx=0):h('498dbf'+d(64*i+16+dx))
    def text(i,s,dx=0,length=0):
        label='label40_'+str(len(texts))
        raw=s.encode().ljust(length,b'\0')
        assert len(raw)+dx<=48
        texts.append((label,raw));j('488d35',label);where(i,dx);h('b9'+d(len(raw))+'f3a4')
    def value(i,off):
        h('8b85'+d(off));where(i,19);call('decimal40')
    L('market_open');imm(128,11);imm(0xe4,0);imm(0xe0,0);go('market_scan')
    L('market_keys')
    for code,n in [(1,'exit'),(59,'exit'),(50,'open'),(23,'installed'),(47,'scan'),(28,'enter'),
                   (0x148,'up'),(0x150,'down'),(0x153,'delete'),(19,'revoke')]:
        key(code,'market_'+n)
    go('refresh')
    L('market_installed');imm(0xe4,1);imm(0xe0,3);go('market_scan')
    L('market_up');h('8b85e4000000 6bc003 3985e0000000');br('86','refresh')
    h('ff8de0000000');go('market_scan')
    L('market_down');h('8b85e4000000 c1e004 83c00f 3985e0000000');br('83','refresh')
    h('ff85e0000000')
    L('market_scan')
    imm(0xec,0);h('8b85e4000000 8d440009 8985d8000000');invoke()
    h('8985e8000000');go('refresh')
    L('market_delete');h('b80d000000');go('market_arm')
    L('market_revoke');h('b80c000000')
    L('market_arm')
    h('83bde400000001');br('85','refresh')
    h('83bd400b000003');br('85','refresh')
    h('83bd540b000002');br('84','refresh')
    h('8985ec000000');go('refresh')
    L('market_enter')
    h('8b85ec000000 85c0');br('85','market_do')
    h('83bde400000000');br('85','market_scan')
    h('83bde800000000');br('85','market_scan')
    h('b80a000000')
    L('market_do');h('8985d8000000 8985ec000000');invoke()
    h('8985e8000000 85c0');br('88','market_err')
    h('8b85ec000000 83f80d');br('84','removed40')
    h('83f80c');br('84','revoked40')
    h('83bd400b000002');br('84','keys40')
    h('83bd580b000000');br('85','updated40')
    msg('installed40_msg','Application installed')
    msg('updated40','Application updated')
    msg('keys40','Signed key policy applied')
    msg('revoked40','Application revoked')
    msg('removed40','Application removed')
    L('market_err');imm(0xec,0);go('refresh')
    L('market_exit');imm(0xec,0);h('6a015b 6a1059 6a015a 6a3b58cd80');go('mode1')

    # Name lookup uses the filtered catalog in U+900 and its signed titles.
    L('name40')
    h('488dbd00090000 b920000000 f2af');br('85','name40_fallback')
    h('ba1f000000 29ca 6bd20c 488db415000c0000 488dbd000b0000 57 6a0c59 f3a4 31c0 48ab 48ab ab 5e c3')
    L('name40_fallback');go('plain_name40')
    L('market_draw')
    h('49bf'+q(VA+0x3000)+'4c89ff');j('488d35','panel40');h('b900010000 f348a5')
    h('83bde400000000');br('84','market_index')
    text(20,'Installed')
    text(21,'R  Revoke    Del  Remove    V  Verify',0,48)
    h('41c787'+d(12*64+8)+d(0x12283f)+'41c787'+d(13*64+8)+d(p.ACTIVE))
    L('market_index')
    h('8b85e0000000 ffc0');where(20,17);call('decimal40')
    h('83bde800000000');br('88','market_feedback')
    h('83bd400b000002');br('84','policy_display40')
    h('488db5600b0000');where(22,19);h('6a0c59 f3a4')
    value(23,0xb44);value(24,0xb48);value(25,0xb4c);value(26,0xb50);value(27,0xb58)
    h('f785500b000010000000');br('84','market_local')
    text(26,'UI + network',31);go('state40')
    L('market_local');text(26,'Local UI',31)
    L('state40')
    h('83bde400000000');br('85','catalog_state40')
    text(28,'Signature verified / Enter to apply');go('publish')
    L('catalog_state40')
    for state,word in [(1,'Installed / verified'),(2,'Removed / floor retained'),(3,'Revoked locally'),(4,'Publisher revoked')]:
        h('83bd540b0000%02x'%state);br('85','notstate'+str(state))
        text(28,word)
        L('notstate'+str(state))
    go('market_feedback')
    L('policy_display40')
    for i,s in enumerate(['Root-signed publisher policy','Next epoch','Publisher count','Revocation mask','Current epoch','Enter applies this policy']):
        text(i+22,s,0,48)
    for i,off in [(23,8),(24,12),(25,16),(26,24)]:value(i,0xb40+off)
    text(28,'Check the epoch and mask before applying');go('publish')
    L('market_feedback')
    h('83bdec0000000c');br('85','remove_confirm')
    text(28,'Enter confirms revocation / Esc cancels',0,48);go('publish')
    L('remove_confirm');h('83bdec0000000d');br('85','market_result')
    text(28,'Enter confirms removal / Esc cancels',0,48);go('publish')
    L('market_result')
    h('8b85e8000000 85c0');br('84','publish')
    for code,s in [(-2,'Empty slot'),(-19,'No package media'),(-74,'Verification failed'),(-116,'Stale version or selection'),
                   (-13,'Not permitted or still running'),(-5,'Storage unavailable'),(-28,'Catalog full')]:
        h('3d'+d(code));br('85','skip_err'+str(-code))
        text(28,s,0,48);go('publish')
        L('skip_err'+str(-code))
    text(28,'Request failed',0,48);go('publish')
    L('decimal40')
    h('31c9 41b80a000000')
    L('div40');h('31d2 41f7f0 80c230 52 ffc1 85c0');br('85','div40')
    L('out40');h('58 aa ffc9');br('85','out40')
    h('c3')
    for name,data in texts:L(name);a.raw.extend(data)
    L('panel40');a.raw.extend(panel())

previous=net.desktop
@contextmanager
def desktop():
    with previous():
        ui=net.driver.ui38;prior=ui.install
        @contextmanager
        def install(mod):
            with prior(mod):
                original=mod.shell37.body
                oldpanel=mod.shell37.panel
                def body(Bytes):
                    class Market(Bytes):
                        def h(self,s):
                            super().h(s)
                            if s=='48ff85c0000000':
                                self.h('4183fd0b');self.r('0f84','market_keys')
                                self.h('4183fd01');self.r('0f85','base_key40')
                                self.h('4183fc3e');self.r('0f84','market_open')
                                self.l('base_key40')
                        def l(self,label):
                            super().l(label)
                            if label=='skip_goals_info':
                                self.h('3d00002040');self.r('0f82','listed')
                                self.h('6641c746287620 8b849d80090000 498d7e2a')
                                self.r('e8','decimal40')
                            if label=='refresh':
                                self.h('83bd800000000b');self.r('0f84','market_draw')
                            if label=='appname':
                                self.h('3d00002040');self.r('0f83','name40');self.l('plain_name40')
                        def finish(self):
                            emit(self)
                            return super().finish()
                    return original(Market)
                def draw(i):
                    data=bytearray(oldpanel(i).replace(b'Native  R39',b'Native  R40'))
                    if i==1:data[1360:1408]=b'F4 Packages   F2 Network   F3 Reset   Enter Open'.ljust(48,b'\0')
                    return bytes(data)
                with patch.object(mod.shell37,'body',body),patch.object(mod.shell37,'panel',draw):yield
        with patch.object(ui,'install',install):yield

@contextmanager
def ecosystem():
    reg,devices=store.extensions(f.registry.emit,net.board.emit)
    with patch.object(net,'desktop',desktop),patch.object(net,'Routes',store.Routes), \
         patch.object(f.registry,'emit',reg),patch.object(net.board,'emit',devices):
        yield
def image(mod,cfg,key):
    with ecosystem():return net.image(mod,cfg,key)
