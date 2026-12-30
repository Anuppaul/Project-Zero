"""Literal x86-64 trusted record window manager."""
import struct
CTL=0x1a7000; WINS=0x1a8000; REQ=0x1a9000; FB=0x1b0000; MAIL=0x199000+176
BG=0x132438; BAR=0x192f43; ACCENT=0x58c7ad; LINE=0x345167; TEXT=0xf0f6fb; MUTED=0xb2cbda
SHADOW=0x0d1b29; BORDER=0x43647c; PANEL=0x203b50; ACTIVE=0x285f70; INACTIVE=0x34495e; CLOSE=0xb84a59
TAB_ACTIVE=0x285f70; TAB_INACTIVE=0x34495e; TAB_CLOSED=0x273448
STRINGS=dict(wm_brand='Project Zero',wm_desktop='Desktop',wm_title1='System',wm_title2='Controls',wm_sys1='x86-64',wm_sys2='Record OS',wm_sys3='বাংলা',wm_help1='Arrows move',wm_help2='+/- resize',wm_help3='1/2 reopen',wm_tab1='1 System',wm_tab2='2 Keys',wm_legend1='Tab focus',wm_legend2='Esc close')
def rodata(a,ro):
    out=bytearray()
    for k,s in STRINGS.items():
        a.labels[k]=ro+len(out);out.extend(s.encode())
    return bytes(out)
def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(v):a.raw.extend(struct.pack('<I',v&0xffffffff))
    def go(s):j('e9',s)
    def b(cc,s):j('0f'+cc,s)
    def call(s):j('e8',s)
    def push():h('53 55 4154 4155 4156')
    def pop():h('415e 415d 415c 5d 5b c3')
    def ret(v):h('48c7c0');d(v);pop()
    def ctlptr():h('4d8da7');d(CTL)
    def ccmp(off,v):h(f'49837c24{off:02x}{v:02x}')
    def cset(off,v):h(f'49c74424{off:02x}');d(v)
    def inc(off):
        name='wm_sat_'+str(len(a.raw));ccmp(off,255);b('84',name);h(f'49ff4424{off:02x}');L(name)
    def record(i):h('4d8db7');d(WINS+(i-1)*64)
    def pickrax():h('48ffc8 48c1e006 4d8db407');d(WINS)
    def imm(op,v):h(op);d(v)
    def rect(x,y,w,ht,c):
        imm('b8',x);imm('ba',y);imm('b9',w);imm('be',ht)
        if c=='title':h('4589e8')
        else:imm('41b8',c)
        call('wm_rect')
    def dyn(dx,dy,dw,dh,c,w=None,ht=None,right=False):
        h('498b4610')
        if right:h('49034620')
        if dx:imm('4805',dx)
        h('498b5618')
        if dy:imm('4881c2',dy)
        if w is None:
            h('498b4e20')
            if dw:imm('4881c1',dw)
        else:imm('b9',w)
        if ht is None:
            h('498b7628')
            if dh:imm('4881c6',dh)
        else:imm('be',ht)
        if c=='title':h('4589e8')
        else:imm('41b8',c)
        call('wm_rect')
    def text_tail(name,w,fg,bg,bad):
        imm('b9',len(STRINGS[name].encode()));j('488d35',name);imm('41b8',w);imm('41b9',fg)
        if bg=='title':h('4589ea')
        else:imm('41ba',bg)
        imm('41bb',48);call('text_draw');h('4885c0');b('85',bad)
    def static(name,x,y,w,fg,bg):
        imm('b8',x);imm('ba',y);text_tail(name,w,fg,bg,'wm_render_bad')
    def tw(name,dx,dy,w,fg,bg):
        h('498b4610');imm('4805',dx);h('498b5618');imm('4881c2',dy);text_tail(name,w,fg,bg,'wm_window_bad')
    L('wm_init');push();ctlptr();h('49833c2400');b('85','wm_init_bad')
    h('4c89e7 31c0 b900060000 fc f348ab 48b8');a.raw.extend(b'PZWND001');h('49890424');cset(8,2)
    for i,values in enumerate(((1,1,40,64,352,240,1,0),(2,1,260,156,344,240,2,0)),1):
        record(i)
        for k,v in enumerate(values):h(f'49c746{k*8:02x}');d(v)
    ret(0);L('wm_init_bad');ret(-22)
    L('wm_validate')
    h('48b8');a.raw.extend(b'PZWND001');h('49390424');b('85','wm_validate_bad')
    ccmp(8,2);b('87','wm_validate_bad')
    for i in (1,2):
        record(i)
        for off,v in ((0,i),(48,i),(56,0)):
            h(f'49837e{off:02x}{v:02x}');b('85','wm_validate_bad')
        h('49837e0801');b('87','wm_validate_bad')
        for off,lo,hi in ((16,12,628),(24,64,416),(32,224,616),(40,160,352)):
            h(f'498b46{off:02x} 483d');d(lo);b('82','wm_validate_bad');h('483d');d(hi);b('87','wm_validate_bad')
        h('498b4610 49034620 483d74020000');b('87','wm_validate_bad')
        h('498b4618 49034628 483da0010000');b('87','wm_validate_bad')
    ccmp(8,0);b('84','wm_validate_none')
    call('wm_pick');h('49837e0801');b('85','wm_validate_bad');h('31c0 c3')
    L('wm_validate_none')
    for i in (1,2):record(i);h('49837e0800');b('85','wm_validate_bad')
    h('31c0 c3');L('wm_validate_bad');h('48c7c0eaffffff c3')
    L('wm_pick');h('498b442408 4885c0');b('84','wm_pick_none');pickrax();h('c3')
    L('wm_pick_none');h('4531f6 c3')
    L('wm_input');push();ctlptr();call('wm_validate');h('4885c0');b('85','wm_input_invalid')
    h('4d8daf');d(MAIL)
    h('498b4500 493b442430');b('86','wm_ignored')
    h('4989442430 498b4510 4989442460 498b4518 4989442468 49837d1801');b('84','wm_key_regular')
    h('49837d1805');b('85','wm_ignored')
    for key,name in ((0x14b,'left'),(0x14d,'right'),(0x148,'up'),(0x150,'down')):
        h('49817d10');d(key);b('84','wm_'+name)
    go('wm_ignored')
    L('wm_key_regular')
    for key,name in ((0x0f,'tab'),(1,'close'),(2,'open1'),(3,'open2'),(0x0c,'shrink'),(0x0d,'grow')):
        h(f'49837d10{key:02x}');b('84','wm_'+name)
    go('wm_ignored')
    for name,off,minv,total,sizeoff,positive in [('left',16,12,628,32,False),('right',16,12,628,32,True),('up',24,64,416,40,False),('down',24,64,416,40,True)]:
        L('wm_'+name);call('wm_pick');h('4d85f6');b('84','wm_ignored')
        h(f'498b46{off:02x}')
        if positive:
            h('4883c010');imm('ba',total);h(f'492b56{sizeoff:02x} 4839d0 480f47c2')
        else:h('4883e810');imm('ba',minv);h('4839d0 480f4cc2')
        h(f'493b46{off:02x}');b('84','wm_ignored');h(f'498946{off:02x}');inc(0x38);go('wm_changed')
    for name,positive in [('grow',True),('shrink',False)]:
        L('wm_'+name);call('wm_pick');h('4d85f6');b('84','wm_ignored');h('498b4620 498b5628')
        if positive:
            h('4883c010 4883c210');imm('b9',628);h('492b4e10 4839c8 480f47c1');imm('b9',416);h('492b4e18 4839ca 480f47d1')
        else:
            h('4883e810 4883ea10');imm('b9',224);h('4839c8 480f42c1');imm('b9',160);h('4839ca 480f42d1')
        h('493b4620');b('85','wm_'+name+'_store');h('493b5628');b('84','wm_ignored')
        L('wm_'+name+'_store');h('49894620 49895628');inc(0x40);go('wm_changed')
    L('wm_tab');call('wm_pick');h('4d85f6');b('84','wm_ignored')
    h('b803000000 492b06 4889c3');pickrax();h('49837e0801');b('85','wm_ignored');h('49895c2408');inc(0x58);go('wm_changed')
    L('wm_close');call('wm_pick');h('4d85f6');b('84','wm_ignored')
    h('49c7460800000000 b803000000 492b06 4889c3');pickrax();h('49837e0801');b('84','wm_close_focus');h('31db')
    L('wm_close_focus');h('49895c2408');inc(0x48);go('wm_changed')
    for i in (1,2):
        L('wm_open'+str(i));record(i);h('49837e0800');b('84','wm_reopen'+str(i))
        ccmp(8,i);b('84','wm_ignored');inc(0x58);go('wm_open_focus'+str(i))
        L('wm_reopen'+str(i));h('49c7460801000000');inc(0x50)
        L('wm_open_focus'+str(i));cset(8,i);go('wm_changed')
    L('wm_changed');inc(0x10);inc(0x20);ret(1)
    L('wm_ignored');inc(0x28)
    L('wm_input_invalid');ret(0)
    L('wm_render');push();ctlptr();call('wm_validate');h('4885c0');b('85','wm_render_bad')
    rect(0,0,640,480,BG);rect(0,0,640,56,BAR);rect(0,54,640,2,ACCENT);rect(14,17,11,22,ACCENT)
    static('wm_brand',32,4,240,TEXT,BAR);static('wm_desktop',470,4,156,MUTED,BAR)
    rect(12,62,616,1,LINE);rect(12,419,616,1,LINE);rect(0,424,640,56,BAR);rect(0,424,640,2,ACCENT)
    for i,x,w in ((1,12,150),(2,170,126)):
        record(i);imm('41bd',TAB_CLOSED);h('49837e0800');b('84','wm_tab_color'+str(i));imm('41bd',TAB_INACTIVE);ccmp(8,i);b('85','wm_tab_color'+str(i));imm('41bd',TAB_ACTIVE)
        L('wm_tab_color'+str(i));rect(x,428,w,48,'title');static('wm_tab'+str(i),x+4,428,w-8,TEXT,'title')
    static('wm_legend1',306,428,150,MUTED,BAR);static('wm_legend2',466,428,160,MUTED,BAR)
    ccmp(8,0);b('84','wm_render_done');ccmp(8,1);b('84','wm_render_1')
    record(1);call('wm_draw_window');h('4885c0');b('85','wm_render_bad');record(2);call('wm_draw_window');h('4885c0');b('85','wm_render_bad');go('wm_render_done')
    L('wm_render_1');record(2);call('wm_draw_window');h('4885c0');b('85','wm_render_bad');record(1);call('wm_draw_window');h('4885c0');b('85','wm_render_bad')
    L('wm_render_done');inc(0x18);ret(0);L('wm_render_bad');ret(-22)
    L('wm_draw_window');h('49837e0800');b('84','wm_window_done')
    imm('41bd',INACTIVE);h('498b06 493b442408');b('85','wm_title_color');imm('41bd',ACTIVE);L('wm_title_color')
    dyn(6,6,0,0,SHADOW);dyn(0,0,0,0,BORDER);dyn(1,1,-2,-2,PANEL)
    dyn(1,1,-2,0,'title',ht=48);dyn(1,1,0,0,ACCENT,w=3,ht=48)
    dyn(-29,12,0,0,CLOSE,w=20,ht=24,right=True)
    for k in range(5):
        dyn(-24+k*2,19+k*2,0,0,TEXT,w=3,ht=3,right=True)
        dyn(-16-k*2,19+k*2,0,0,TEXT,w=3,ht=3,right=True)
    dyn(12,52,-24,0,LINE,ht=2)
    h('49833e01');b('85','wm_draw_help')
    tw('wm_title1',10,1,184,TEXT,'title');tw('wm_sys1',12,54,200,TEXT,PANEL);tw('wm_sys2',12,106,200,MUTED,PANEL)
    h('49817e28d0000000');b('82','wm_window_done');tw('wm_sys3',12,158,200,ACCENT,PANEL);go('wm_window_done')
    L('wm_draw_help');tw('wm_title2',10,1,184,TEXT,'title');tw('wm_help1',12,54,200,TEXT,PANEL);tw('wm_help2',12,106,200,MUTED,PANEL)
    h('49817e28d0000000');b('82','wm_window_done');tw('wm_help3',12,158,200,ACCENT,PANEL)
    L('wm_window_done');h('31c0 c3');L('wm_window_bad');h('48c7c0eaffffff c3')
    L('wm_rect')
    h('4885c9');b('8e','wm_rect_done');h('4885f6');b('8e','wm_rect_done')
    h('4885c0');b('89','wm_rect_xpos');h('4801c1 31c0 4885c9');b('8e','wm_rect_done')
    L('wm_rect_xpos');h('4885d2');b('89','wm_rect_ypos');h('4801d6 31d2 4885f6');b('8e','wm_rect_done')
    L('wm_rect_ypos');h('483d80020000');b('83','wm_rect_done');h('4881fae0010000');b('83','wm_rect_done')
    imm('41b9',640);h('4929c1 4c39c9 490f47c9');imm('41ba',480);h('4929d2 4c39d6 490f47f2')
    h('4869d2000a0000 488d1482 498dbc17');d(FB)
    h('4989c9 4989f2');imm('41bb',640);h('4d29cb 49c1e302 4181e0ffffff00 4489c0 fc')
    L('wm_rect_row');h('4c89c9 f3ab 4c01df 49ffca');b('85','wm_rect_row')
    L('wm_rect_done');h('31c0 c3')
