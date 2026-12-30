"""Literal Linux x86-64 GTK frontend. External packing and relocations only."""
from pathlib import Path
import sys
from build import records, pinned
from gtk_elf import pack
import surrounding
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image, imm

CAT='471e1115500bac5c47ee34be2c2c901d7f7552cd131f078519a809cf6e610358'
def build(path):
    row=records(pinned(path,CAT))[288]
    a=Image()
    h,L,r=a.h,a.label,a.rel
    imports=[]
    def host(name,op='ff15'):
        if name not in imports: imports.append(name)
        r(op,'@'+name)
    def call(name):r('e8',name)
    def jump(name):r('e9',name)
    slots={'window':0,'box':8,'label':16,'im':24,'clip':32,'status':40,
           'epoch':48,'scroll':56,'state':128,'length':128,'cursor':132,
           'anchor':136,'plen':140,'pc':144,'text':148,'pre':1172,
           'before':2304,'selected':3376,'after':4448,'left':5520,'right':6592,
           'area':7720,'pos':7744,'area_y':7724,'area_w':7728,'area_h':7732,'pos_y':7748}
    strings={
        'title':'Project Zero Input',
        'style':('window { background-color: #f7f6f1; color: #233631; } '
                 'scrolledwindow { background-color: #ffffff; border: 1px solid #c9d2cb; border-radius: 10px; } '
                 'viewport { background-color: transparent; } '
                 'scrolledwindow label { color: #132b26; padding: 13px 16px; } '
                 'label { color: #44584f; }'),

        'heading':'<span size="large" weight="bold">English  ·  বাংলা</span>',
        'tip':'Shift + arrows to select     Ctrl + C / V to copy or paste     Ctrl + Q to close',
        'warn':'Edit refused. Check the text boundary or 1,024-byte limit.',
        'pasteerr':'Paste cancelled. The selection changed or no text was available.',
        'clipname':'CLIPBOARD',
        'markup':'<span size="x-large">%s<span underline="single" foreground="#087365">%s</span><span foreground="#087365">│</span><span underline="single" foreground="#087365">%s</span><span background="#c0dce9" foreground="#13374a">%s</span>%s</span>',
        'reverse':'<span size="x-large">%s<span background="#c0dce9" foreground="#13374a">%s</span><span underline="single" foreground="#087365">%s</span><span foreground="#087365">│</span><span underline="single" foreground="#087365">%s</span>%s</span>'}
    # glibc entry with the original stack and argument vector.
    h('31ed 4989d1 5e 4889e2 4883e4f0 50 54 4531c0 31c9')
    r('488d3d','main');host('__libc_start_main');h('0f0b')
    L('main');h('53 31ff 31f6');host('gtk_init_check');h('85c0');r('0f84','no_display')
    host('gtk_css_provider_new');h('4889c3 4889c7');r('488d35','style')
    h('48c7c2ffffffff 31c9');host('gtk_css_provider_load_from_data')
    host('gdk_screen_get_default');h('4889c7 4889de ba58020000')
    host('gtk_style_context_add_provider_for_screen')
    h('4889df');host('g_object_unref')
    h('31ff');host('gtk_window_new');r('488905','window')
    h('4889c7');r('488d35','title');host('gtk_window_set_title')
    r('488b3d','window');h('be60020000 bae0000000');host('gtk_window_set_default_size')
    r('488b3d','window');h('be18000000');host('gtk_container_set_border_width')
    h('bf01000000 be10000000');host('gtk_box_new');r('488905','box')
    r('488b3d','window');h('4889c6');host('gtk_container_add')
    for name in ['heading','label','status']:
        h('31ff');host('gtk_label_new');h('4889c3')
        if name!='heading':r('488905',name)
        h('4889df 0f57c0');host('gtk_label_set_xalign')
        if name=='heading':
            h('4889df');r('488d35','heading');host('gtk_label_set_markup')
        else:
            h('4889df be01000000');host('gtk_label_set_line_wrap')
            h('4889df be02000000');host('gtk_label_set_line_wrap_mode')
        if name=='label':
            h('31ff 31f6');host('gtk_scrolled_window_new');r('488905','scroll')
            h('4889c7 be02000000 ba01000000');host('gtk_scrolled_window_set_policy')
            r('488b3d','scroll');h('4889de');host('gtk_container_add')
            r('488b1d','scroll')
        r('488b3d','box');h('4889de')
        h('ba01000000 b901000000' if name=='label' else '31d2 31c9')
        h('4531c0');host('gtk_box_pack_start')
    host('gtk_im_multicontext_new');r('488905','im')
    r('488d3d','clipname');h('31f6');host('gdk_atom_intern');h('4889c7')
    host('gtk_clipboard_get');r('488905','clip')
    for obj,sig,func in [('window','destroy','quit'),('window','key-press-event','key'),
            ('window','key-release-event','release'),('window','focus-in-event','focus'),('label','size-allocate','reveal'),
            ('window','focus-out-event','blur'),('im','commit','commit'),
            ('im','preedit-changed','changed'),('im','retrieve-surrounding','surround'),
            ('im','delete-surrounding','delete_request')]:
        strings['signal_'+sig]=sig
        r('488b3d',obj);r('488d35','signal_'+sig);r('488d15',func)
        h('31c9 4531c0 4531c9');host('g_signal_connect_data')
    r('488b3d','window');host('gtk_widget_realize')
    r('488b3d','window');host('gtk_widget_get_window')
    h('4889c6');r('488b3d','im');host('gtk_im_context_set_client_window')
    call('refresh')
    r('488b3d','window');host('gtk_widget_show_all')
    host('gtk_main')
    r('488b3d','im');h('31f6');host('gtk_im_context_set_client_window')
    r('488b3d','im');host('g_object_unref')
    h('31c0 5b c3')
    L('no_display');h('b802000000 5b c3')
    L('quit');host('gtk_main_quit','ff25')
    L('focus');h('53');r('488b3d','im');host('gtk_im_context_focus_in');h('31c0 5b c3')
    L('blur');h('53');r('488b3d','im');host('gtk_im_context_reset')
    r('488b3d','im');host('gtk_im_context_focus_out');h('31c0 5b c3')
    L('release');r('488b3d','im');host('gtk_im_context_filter_keypress','ff25')
    L('surround');h('53');r('488d35','text');r('8b15','length');r('8b0d','cursor')
    host('gtk_im_context_set_surrounding');h('b801000000 5b c3')
    L('delete_request');h('53');r('488d3d','state');call('erase')
    h('85c0');r('0f84','refused_delete');call('success');h('b801000000')
    L('refused_delete');h('5b c3')
    # Preedit cursor arrives in Unicode scalars. State and GTK surrounding use bytes.
    L('commit');h('53 4889f3 4889df be01040000');host('strnlen')
    h('4889c1 4889da be01000000 4531c0 4531c9');call('edit');h('5b c3')
    L('changed');h('53 4883ec10 4889e6 31d2 488d4c2408')
    host('gtk_im_context_get_preedit_string')
    h('488b1c24 4885db');r('0f84','changed_done')
    h('4889df be01040000');host('strnlen')
    h('4889c1 4889da 31f6 448b442408 4531c9');call('edit')
    h('4889df');host('g_free')
    L('changed_done');h('4883c410 5b c3')
    L('edit');h('53');r('488d3d','state');call('adapter')
    h('4885c0 5b');r('0f88','reject')
    L('success');r('48ff05','epoch');jump('refresh')
    L('reject');r('488d35','warn');jump('status_text')
    L('paste_error');r('488d35','pasteerr')
    L('status_text');r('488b3d','status');host('gtk_label_set_text','ff25')
    # Split text and composition around their byte offsets before markup escaping.
    L('refresh');h('53');r('8b05','cursor');r('8b15','anchor')
    h('39d0');r('0f86','split');h('92')
    L('split')
    r('488d35','text');r('488d3d','before');h('89c1 f3a4 c60700')
    r('488d3d','selected');h('89d1 29c1 f3a4 c60700')
    r('488d3d','after');r('8b0d','length');h('29d1 f3a4 c60700')
    r('488d35','pre');r('488d3d','left');r('8b0d','pc');h('f3a4 c60700')
    r('488d3d','right');r('8b0d','plen');r('2b0d','pc');h('f3a4 c60700')
    r('488d35','before');r('4c8d0d','after')
    r('8b05','cursor');r('3b05','anchor');r('0f87','at_end')
    r('488d3d','markup');r('488d15','left');r('488d0d','right');r('4c8d05','selected');jump('format')
    L('at_end');r('488d3d','reverse');r('488d15','selected');r('488d0d','left');r('4c8d05','right')
    L('format');h('31c0');host('g_markup_printf_escaped')
    h('4889c3 4889c6');r('488b3d','label');host('gtk_label_set_markup')
    h('4889df');host('g_free')
    r('488d35','tip');call('status_text')
    h('5b')
    L('reveal');h('53')
    r('488b3d','label');host('gtk_label_get_layout')
    h('4889c7');r('8b35','cursor');r('0335','pc');r('488d15','area')
    host('pango_layout_index_to_pos')
    r('488b3d','label');r('488d35','pos');r('488d15','pos_y')
    host('gtk_label_get_layout_offsets')
    for field,off in [('area','pos'),('area_y','pos_y')]:
        r('8b05',field);h('c1f80a');r('0305',off);r('8905',field)
    r('8b05','area_h');h('c1f80a ffc0');r('8905','area_h');h('b801000000');r('8905','area_w')
    # Keep the caret visible after line wrap, selection and reallocation.
    r('488b3d','scroll');host('gtk_scrolled_window_get_vadjustment')
    h('4889c7');r('8b05','area_y');h('f20f2ac0')
    r('0305','area_h');h('f20f2ac8');host('gtk_adjustment_clamp_page')
    r('488b3d','label');r('488b35','window');r('8b15','area');r('8b0d','area_y')
    r('4c8d05','area');r('4c8d0d','area_y');host('gtk_widget_translate_coordinates')
    h('85c0');r('0f84','reveal_done')
    r('488b3d','im');r('488d35','area');host('gtk_im_context_set_cursor_location')
    L('reveal_done')
    h('5b c3')
    # GTK input filter takes first refusal. Keep the event alive in rbx.
    L('key');h('53 4154 4155 4889f3 448b631c 448b6b18')
    r('488b3d','im');host('gtk_im_context_filter_keypress')
    h('85c0');r('0f85','handled')
    h('41f7c504000000');r('0f84','plain')
    # A secondary Bangla group may map the shortcut keys to Unicode.
    # Resolve their group-zero symbols without changing the actual input group.
    h('4181fcff000000');r('0f86','shortcut')
    h('4883ec10 0fb74330 890424 48c744240400000000')
    r('488b3d','window');host('gtk_widget_get_display')
    h('4889c7');host('gdk_keymap_get_for_display')
    h('4889c7 4889e6');host('gdk_keymap_lookup_key')
    h('4189c4 4883c410')
    L('shortcut');h('4183cc20')
    for key,tag in [('q','close'),('a','all'),('c','copy'),('x','copy'),('v','paste')]:
        h('4183fc'+format(ord(key),'02x'));r('0f84',tag)
    jump('pass')
    L('plain')
    for key,tag in [(0xff08,'back'),(0xffff,'del'),(0xff50,'home'),(0xff57,'end'),(0xff51,'prev'),(0xff53,'next'),(0xff1b,'cancel')]:
        h('4181fc'+imm(key));r('0f84',tag)
    L('pass');h('31c0');jump('key_ret')
    L('handled');h('b801000000')
    L('key_ret');h('415d 415c 5b c3')
    L('close');r('488b3d','window');host('gtk_widget_destroy');jump('handled')
    for label,op in [('back',4),('del',5),('cancel',2)]:
        L(label);h('be'+imm(op));jump('simple')
    L('simple');h('31d2 31c9 4531c0 4531c9');call('edit');jump('handled')
    L('all');r('448b05','length');h('4531c9');jump('select')
    L('home');h('4531c0');jump('point')
    L('end');r('448b05','length');jump('point')
    # Probe byte offsets until the transaction admits a grapheme boundary.
    for label,step in [('prev','41ffcc'),('next','41ffc4')]:
        L(label);r('448b25','cursor')
        L(label+'_try')
        h(step);r('443b25','length');r('0f87','handled')
        h('4589e0 4589e1 41f6c501');r('0f84',label+'_probe')
        r('448b0d','anchor')
        L(label+'_probe');r('488d3d','state');h('be03000000 31d2 31c9');call('adapter')
        h('4885c0');r('0f88',label+'_try')
        call('success');jump('handled')
    L('point');h('4589c1 41f6c501');r('0f84','select');r('448b0d','anchor')
    L('select');h('be03000000 31d2 31c9');call('edit');jump('handled')
    L('copy');r('8b05','cursor');r('8b15','anchor');h('39d0');r('0f84','handled')
    r('0f82','copy_ordered');h('92')
    L('copy_ordered');h('29c2');r('488d35','text');h('4801c6');r('488b3d','clip');host('gtk_clipboard_set_text')
    h('4183fc78');r('0f85','handled');h('be01000000');jump('simple')
    L('paste');r('488b15','epoch');r('488d35','onpaste');r('488b3d','clip')
    host('gtk_clipboard_request_text');jump('handled')
    L('onpaste');r('483b15','epoch');r('0f85','paste_error')
    h('4885f6');r('0f84','paste_error');h('803e00');r('0f84','paste_error');jump('commit')
    for name,s in strings.items():
        L(name);a.b.extend(s.encode()+b'\0')
    while len(a.b)%16: h('00')
    surrounding.append(a,row[2])
    return pack(a,imports,slots)

if __name__=='__main__':
    out=Path(sys.argv[2])
    out.write_bytes(build(Path(sys.argv[1])))
    out.chmod(0o755)
