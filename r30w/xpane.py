"""External literal native window layout, geometry and presentation callbacks."""
from byte_layout import imm
slots={
 'panel':8000,'pbytes':8008,'lbytes':8016,'width':8024,'height':8028,
 'scroll_line':8032,'visible':8036,'desired':8040,'affinity':8044,
 'layout_ok':8048,'backup':0x1000,
 'view_desc':0x2000,'shape_desc':0x2020,'req':0x2040,'rend':0x2100,
 'result':0x2180,'out_cursor':0x2180,'out_anchor':0x2184,'out_desired':0x2188,
 'out_scroll':0x218c,'out_x':0x2190,'out_line':0x2194,'out_view':0x2198,'out_affinity':0x219c,
 'projected':0x3000,'p_cursor':0x3004,'p_anchor':0x3008,
 'layout':0x34000,'canvas':0x55000,
 'break_desc':0x2200,'display_text':0x157000,'area':0x21c0,'area_y':0x21c4,'area_w':0x21c8,'area_h':0x21cc,
}

def append(a,host,modern=True):
    h,L,r=a.h,a.label,a.rel
    def field(slot,off,v):
        r('488d05',slot);h('c780'+imm(off)+imm(v))
    def loadfield(slot,off,src):
        r('488d05',slot);r('8b15',src);h('8990'+imm(off))
    def addr(slot,off,target):
        r('488d05',slot);r('488d15',target);h('488990'+imm(off))
    def call(x):r('e8',x)
    def j(x):r('e9',x)
    L('snapshot');r('488d35','state');r('488d3d','backup');h('b914080000 f3a4 c3')
    L('restore');r('488d35','backup');r('488d3d','state');h('b914080000 f3a4 c3')
    L('reset_goal');h('b8ffffffff');r('8905','desired');r('8905','affinity');h('c3')
    L('refresh');h('53')
    addr('view_desc',0,'adapter');addr('view_desc',8,'shape_code');addr('view_desc',16,'shape_desc')
    field('view_desc',24,32);field('view_desc',28,0)
    addr('shape_desc',0,'shape_font');field('shape_desc',8,387272);field('shape_desc',12,0)
    addr('shape_desc',16,'shape_unicode');field('shape_desc',24,15656);field('shape_desc',28,0)
    r('488d3d','state');h('be14080000');r('488d15','view_desc');h('b920000000');r('4c8d05','projected');h('41b920000300')
    call('projection_code');h('4885c0');r('0f88','refresh_fail')
    r('488905','pbytes')
    if modern:
        r('488d3d','display_text');r('488d35','text');r('8b0d','cursor');h('f3a4')
        r('488d35','pre');r('8b0d','plen');h('f3a4')
        r('488d35','text');r('8b05','cursor');h('4801c6');r('8b0d','length');h('29c1 f3a4')
        addr('break_desc',0,'display_text');loadfield('break_desc',8,'projected');field('break_desc',12,0)
        addr('break_desc',16,'break_code');addr('break_desc',24,'break_asset');field('break_desc',32,29656);field('break_desc',36,0)
    r('488d3d','projected');r('488b35','pbytes')
    r('8b15','width');h('83ea1a')
    if modern:r('488d0d','break_desc')
    else:h('31c9')
    r('4c8d05','layout');h('41b940000200');call('layout_code')
    h('4885c0');r('0f88','refresh_fail');r('488905','lbytes')
    r('8b05','height');h('83e830 31d2 b930000000 f7f1 ffc0');r('8905','visible')
    h('31ff 31f6 31d2 31c9');call('geo')
    h('4885c0');r('0f88','refresh_fail')
    call('record_geometry');call('paint')
    h('4885c0');r('0f88','refresh_fail')
    h('b801000000');r('8905','layout_ok');h('31c0 5b c3')
    L('refresh_fail');h('31c0');r('8905','layout_ok');r('488d3d','canvas');r('8b0d','width');r('0faf0d','height');h('b8f4f8f200 f3ab');call('present');h('48c7c0eaffffff 5b c3')
    # geo(op,extend,x,y). Request includes grapheme tables and state.
    L('geo');h('53');r('488d05','req');h('8938 89700c 89501c 894820')
    loadfield('req',4,'p_cursor');loadfield('req',8,'p_anchor')
    loadfield('req',16,'desired');loadfield('req',20,'scroll_line');loadfield('req',24,'visible')
    r('488d05','req');r('488d15','projected');h('8b12 895024')
    loadfield('req',40,'affinity');field('req',44,0)
    addr('req',48,'state');addr('req',56,'grapheme_code');addr('req',64,'shape_unicode');field('req',72,15656);field('req',76,0)
    r('488d3d','layout');r('488b35','lbytes');r('488d15','req');h('b950000000');r('4c8d05','result');h('41b920000000');call('geom_code');h('5b c3')
    L('record_geometry')
    for out,var in [('out_scroll','scroll_line'),('out_desired','desired'),('out_affinity','affinity')]:
        r('8b05',out);r('8905',var)
    h('c3')
    L('paint');h('53')
    loadfield('rend',0,'width');loadfield('rend',4,'height')
    for i,v in enumerate((12,40,0x18362d,0xf2f8f4,0xbcdde5,0x116c60,0x18362d,256,48,0),2):
        field('rend',4*i,v)
    addr('rend',48,'raster_code');addr('rend',56,'raster_atlas');field('rend',64,447153);field('rend',68,0);field('rend',72,0);field('rend',76,0)
    addr('rend',80,'layout');r('488d05','rend');r('488b15','lbytes');h('48895058')
    loadfield('rend',96,'scroll_line');field('rend',100,0);addr('rend',104,'layout_code');loadfield('rend',112,'out_line');loadfield('rend',116,'out_x')
    if modern:addr('rend',120,'break_desc')
    r('488d3d','projected');r('488b35','pbytes');r('488d15','rend');h('b980000000' if modern else 'b978000000');r('4c8d05','canvas')
    r('448b0d','width');r('440faf0d','height');call('viewport_code')
    h('4885c0');r('0f88','paint_done')
    call('present');h('4885c0');r('0f88','paint_done')
    r('8b05','out_line');r('2b05','scroll_line');r('3b05','visible');r('0f83','paint_ok')
    h('6bc030 83c008');r('8905','area_y')
    r('8b05','out_x');h('83c00c');r('8905','area')
    h('b802000000');r('8905','area_w');h('b828000000');r('8905','area_h')
    call('xim_geometry')
    L('paint_ok');h('31c0')
    L('paint_done');h('5b c3')
def assets(a,rows,modern=True):
    for name,i in [('shape_code',298),('raster_code',300),('projection_code',293),('grapheme_code',135),('layout_code',302 if modern else 295),('geom_code',296),('viewport_code',303 if modern else 297)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[i][2])
    if modern:
        while len(a.b)%16:a.h('00')
        a.label('break_code');a.b.extend(rows[301][2])
    while len(a.b)%4096:a.h('00')
    a.label('native_ro_start')
    for name,i in [('shape_font',177),('shape_unicode',133),('raster_atlas',299)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[i][2])

    if modern:
        while len(a.b)%16:a.h('00')
        a.label('break_asset');a.b.extend(rows[161][2])
