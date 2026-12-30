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
 'area':0x21c0,'area_y':0x21c4,'area_w':0x21c8,'area_h':0x21cc,
}

def append(a,host):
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
    r('488905','pbytes');r('488d3d','projected');h('4889c6')
    r('8b15','width');h('83ea1a 31c9');r('4c8d05','layout');h('41b940000200');call('layout_code')
    h('4885c0');r('0f88','refresh_fail');r('488905','lbytes')
    r('8b05','height');h('83e830 31d2 b930000000 f7f1 ffc0');r('8905','visible')
    h('31ff 31f6 31d2 31c9');call('geo')
    h('4885c0');r('0f88','refresh_fail')
    call('record_geometry');call('paint')
    h('4885c0');r('0f88','refresh_fail')
    h('b801000000');r('8905','layout_ok');h('31c0 5b c3')
    L('refresh_fail');h('31c0');r('8905','layout_ok');r('488d3d','canvas');r('8b0d','width');r('0faf0d','height');h('b8f4f8f200 f3ab');r('488b3d','panel');host('gtk_widget_queue_draw');h('48c7c0eaffffff 5b c3')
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
    r('488d3d','projected');r('488b35','pbytes');r('488d15','rend');h('b978000000');r('4c8d05','canvas')
    r('448b0d','width');r('440faf0d','height');call('viewport_code')
    h('4885c0');r('0f88','paint_done')
    r('488b3d','panel');host('gtk_widget_queue_draw')
    r('8b05','out_line');r('2b05','scroll_line');r('3b05','visible');r('0f83','paint_ok')
    h('6bc030 83c008');r('8905','area_y')
    r('8b05','out_x');h('83c00c');r('8905','area')
    h('b802000000');r('8905','area_w');h('b828000000');r('8905','area_h')
    r('488b3d','im');h('4885ff');r('0f84','paint_ok');r('488d35','area');host('gtk_im_context_set_cursor_location')
    L('paint_ok');h('31c0')
    L('paint_done');h('5b c3')
    L('allocate');h('53 8b4608 8b4e0c')
    h('3da0000000');r('0f82','alloc_done');h('83f960');r('0f82','alloc_done')
    h('ba00040000 39d0 0f47c2 ba00010000 39d1 0f47ca')
    r('8905','width');r('890d','height')
    call('refresh');h('4885c0');r('0f89','alloc_done');call('reject')
    L('alloc_done');h('5b c3')
    L('native_draw');h('53 4154 4155 4889f3')
    r('488d3d','canvas');h('be01000000');r('8b15','width');r('8b0d','height');h('448d049500000000')
    host('cairo_image_surface_create_for_data');h('4989c4 4889c7');host('cairo_surface_status')
    h('85c0');r('0f85','surface_destroy')
    h('4889df 4c89e6 660f57c0 660f57c9');host('cairo_set_source_surface')
    h('4889df');host('cairo_paint')
    L('surface_destroy');h('4c89e7');host('cairo_surface_destroy');h('31c0 415d 415c 5b c3')
    for n,op in [('prev',1),('next',2),('up',3),('down',4)]:
        L(n);h('41bc'+imm(op));j('navigate')
    L('navigate');r('8b05','plen');h('85c0');r('0f84','navigate_ready')
    r('488b3d','im');host('gtk_im_context_reset')
    L('navigate_ready');r('8b05','layout_ok');h('85c0');r('0f84','handled');h('4489e7 4489ee 83e601 31d2 31c9');call('geo');h('4885c0');r('0f88','handled')
    call('apply_geo');j('handled')
    L('apply_geo');h('53');call('snapshot')
    r('448b05','out_cursor');r('448b0d','out_anchor')
    r('488d3d','state');h('be03000000 31d2 31c9');call('adapter');h('4885c0');r('0f88','apply_fail')
    call('record_geometry');call('refresh');h('4885c0');r('0f88','apply_rollback')
    r('48ff05','epoch');h('5b c3')
    L('apply_rollback');call('restore');call('reset_goal');call('refresh')
    L('apply_fail');call('reject');h('5b c3')
    L('press');h('837e3401');r('0f85','ignore');h('53 4154 4155 4889f3 448b6e30')
    r('488b3d','im');host('gtk_im_context_reset')
    h('b801000000');r('8905','drag');j('locate')
    L('motion');r('8b05','drag');h('85c0');r('0f84','ignore');h('f7463000010000');r('0f84','ignore')
    h('53 4154 4155 4889f3 41bd01000000')
    L('locate');r('8b05','layout_ok');h('85c0');r('0f84','pointer_done');h('f2440f2c6318 4183ec0c f20f2c4320 99 b930000000 f7f9 89c1 4489e2 bf05000000 4489ee 83e601');call('geo')
    h('4885c0');r('0f88','pointer_done');call('apply_geo')
    L('pointer_done');h('b801000000 415d 415c 5b c3')
    L('release_btn');h('837e3401');r('0f85','ignore');h('31c0');r('8905','drag');h('ffc0 c3')
    L('ignore');h('31c0 c3')
    L('wheel');r('8b05','layout_ok');h('85c0');r('0f84','ignore');h('53 4883ec10 4889f3 4889f7 4889e6');host('gdk_event_get_scroll_direction')
    h('85c0');r('0f84','smooth');h('8b0424 83f800');r('0f84','scroll_up');h('83f801');r('0f84','scroll_down');j('wheel_done')
    L('smooth');h('4889df 4889e6 488d542408');host('gdk_event_get_scroll_deltas')
    h('85c0');r('0f84','wheel_done');h('f20f10442408 660f57c9 660f2ec1');r('0f87','scroll_down');r('0f82','scroll_up');j('wheel_done')
    L('scroll_up');r('8b05','scroll_line');h('85c0');r('0f84','wheel_done');h('ffc8');j('scroll_set')
    L('scroll_down');r('8b05','scroll_line');h('ffc0')
    L('scroll_set');r('8b15','scroll_line');h('891424');r('8905','scroll_line');h('bf06000000 31f6 31d2 31c9');call('geo');h('4885c0');r('0f88','wheel_restore');call('record_geometry');call('paint');h('4885c0');r('0f89','wheel_done')
    L('wheel_restore');h('8b0424');r('8905','scroll_line');h('bf06000000 31f6 31d2 31c9');call('geo');h('4885c0');r('0f88','wheel_done');call('record_geometry');call('paint')
    L('wheel_done');h('b801000000 4883c410 5b c3')

def assets(a,rows):
    for name,i in [('shape_code',298),('raster_code',300),('projection_code',293),('grapheme_code',135),('layout_code',295),('geom_code',296),('viewport_code',297)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[i][2])
    while len(a.b)%4096:a.h('00')
    a.label('native_ro_start')
    for name,i in [('shape_font',177),('shape_unicode',133),('raster_atlas',299)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[i][2])
