"""External literal x86-64 byte placement for the actual native preview pane."""
pane_slots={'native_panel':8000,'native_label':8008,'view_descriptor':8192,'shape_descriptor':8224,'render_descriptor':8256,'projected':0x3000,'canvas':0x34000}
pane_strings={
    'native_ok':'Native English / Bengali composition',
    'native_refused':'Native preview unavailable for this text or viewport; editing state preserved.',
}
W,H=560,192
PIX=W*H

def add_widgets(a,host):
    h,L,r=a.h,a.label,a.rel
    r('488d3d','native_ok');host('gtk_label_new');r('488905','native_label')
    h('4889c7 0f57c0');host('gtk_label_set_xalign')
    r('488b3d','box');r('488b35','native_label');h('31d2 31c9 4531c0');host('gtk_box_pack_start')
    host('gtk_drawing_area_new');r('488905','native_panel')
    h('4889c7 be30020000 bac0000000');host('gtk_widget_set_size_request')
    r('488b3d','box');r('488b35','native_panel');h('31d2 31c9 4531c0');host('gtk_box_pack_start')

def append_pane(a,host):
    from byte_layout import imm
    h,L,r=a.h,a.label,a.rel
    def field(slot,off,v):
        r('488d05',slot);h('c780'+imm(off)+imm(v))
    def addr(slot,off,target):
        r('488d05',slot);r('488d15',target);h('488990'+imm(off))
    L('native_refresh');h('53')
    addr('view_descriptor',0,'ime_state_code')
    addr('view_descriptor',8,'shape_code')
    addr('view_descriptor',16,'shape_descriptor')
    field('view_descriptor',24,32);field('view_descriptor',28,0)
    addr('shape_descriptor',0,'shape_font');field('shape_descriptor',8,387272);field('shape_descriptor',12,0)
    addr('shape_descriptor',16,'shape_unicode');field('shape_descriptor',24,15656);field('shape_descriptor',28,0)
    r('488d3d','state');h('be14080000');r('488d15','view_descriptor');h('b920000000');r('4c8d05','projected');h('41b920000300')
    r('e8','projection_code');h('4885c0');r('0f88','native_fail')
    h('4889c3')
    for i,v in enumerate((W,H,12,46,0x18362d,0xf2f8f4,0xbcdde5,0x116c60,0x18362d,256,48,0)):
        field('render_descriptor',4*i,v)
    addr('render_descriptor',48,'raster_code');addr('render_descriptor',56,'raster_atlas')
    field('render_descriptor',64,447073);field('render_descriptor',68,0);field('render_descriptor',72,0);field('render_descriptor',76,0)
    r('488d3d','projected');h('4889de');r('488d15','render_descriptor');h('b950000000');r('4c8d05','canvas');h('41b9'+imm(PIX))
    r('e8','render_code');h('4885c0');r('0f88','native_fail')
    r('488d35','native_ok');r('e9','native_status')
    L('native_fail');r('488d3d','canvas');h('b8f4f8f200 b9'+imm(PIX)+' f3ab')
    r('488d35','native_refused')
    L('native_status');r('488b3d','native_label');host('gtk_label_set_text')
    r('488b3d','native_panel');host('gtk_widget_queue_draw')
    h('5b c3')
    # The callback presents native RGB pixels, not host-rendered text.
    L('native_draw');h('53 4154 4155 4889f3')
    r('488d3d','canvas');h('be01000000 ba'+imm(W)+' b9'+imm(H)+' 41b8'+imm(W*4))
    host('cairo_image_surface_create_for_data');h('4989c4 4889c7');host('cairo_surface_status')
    h('85c0');r('0f85','surface_destroy')
    h('4889df 4c89e6 660f57c0 660f57c9');host('cairo_set_source_surface')
    h('4889df');host('cairo_paint')
    L('surface_destroy');h('4c89e7');host('cairo_surface_destroy');h('31c0 415d 415c 5b c3')

def pane_assets(a,rows,render):
    for name,ident in [('ime_state_code',288),('shape_code',290),('raster_code',292),('projection_code',293),('render_code',None)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[ident][2] if ident else render.read_bytes())
    while len(a.b)%4096:a.h('00')
    a.label('native_ro_start')
    for name,ident in [('shape_font',177),('shape_unicode',133),('raster_atlas',291)]:
        while len(a.b)%16:a.h('00')
        a.label(name);a.b.extend(rows[ident][2])
