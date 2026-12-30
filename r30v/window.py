"""Literal Linux x86-64 GTK frontend. External packing and relocations only."""
from pathlib import Path
import sys
from gtk_elf import pack

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r30q"))
from build import records, pinned
import surrounding
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r30r"))

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r24a'))
from byte_layout import Image, imm
import pane

def build(path):
    rows=records(path.read_bytes())
    assert len(rows)==181 and all(i in rows for i in (295,296,297,298,299,300))
    a=Image()
    h,L,r=a.h,a.label,a.rel
    imports=[]
    def host(name,op='ff15'):
        if name not in imports: imports.append(name)
        r(op,'@'+name)
    def call(name):r('e8',name)
    def jump(name):r('e9',name)
    slots={'window':0,'im':24,'clip':32,'epoch':48,'drag':72,'state':128,'length':128,'cursor':132,
           'anchor':136,'plen':140,'pc':144,'text':148,'pre':1172}
    slots.update(pane.slots)
    strings={'title':'Project Zero Input','clipname':'CLIPBOARD','lf':'\n'}
    # glibc entry with the original stack and argument vector.
    h('31ed 4989d1 5e 4889e2 4883e4f0 50 54 4531c0 31c9')
    r('488d3d','main');host('__libc_start_main');h('0f0b')
    L('main');h('53 31ff 31f6');host('gtk_init_check');h('85c0');r('0f84','no_display')
    h('31ff');host('gtk_window_new');r('488905','window')
    h('4889c7');r('488d35','title');host('gtk_window_set_title')
    r('488b3d','window');h('be30020000 bac0000000');host('gtk_window_set_default_size')
    host('gtk_drawing_area_new');r('488905','panel')
    h('4889c7 bea0000000 ba60000000');host('gtk_widget_set_size_request')
    r('488b3d','panel');h('be0403a000');host('gtk_widget_add_events')
    r('488b3d','window');r('488b35','panel');host('gtk_container_add')
    h('b830020000');r('8905','width');h('b8c0000000');r('8905','height');call('reset_goal')
    host('gtk_im_multicontext_new');r('488905','im')
    r('488d3d','clipname');h('31f6');host('gdk_atom_intern');h('4889c7')
    host('gtk_clipboard_get');r('488905','clip')
    for obj,sig,func in [('window','unrealize','detach'),('window','destroy','quit'),('window','key-press-event','key'),
            ('window','key-release-event','release'),('window','focus-in-event','focus'),('panel','size-allocate','allocate'),
            ('panel','button-press-event','press'),('panel','button-release-event','release_btn'),
            ('panel','motion-notify-event','motion'),('panel','scroll-event','wheel'),('panel','draw','native_draw'),('window','focus-out-event','blur'),('im','commit','commit'),
            ('im','preedit-changed','changed'),('im','retrieve-surrounding','surround'),
            ('im','delete-surrounding','delete_request')]:
        strings['signal_'+sig]=sig
        r('488b3d',obj);r('488d35','signal_'+sig);r('488d15',func)
        h('31c9 4531c0');h('41b901000000' if sig=='draw' else '4531c9');host('g_signal_connect_data')
    r('488b3d','window');host('gtk_widget_realize')
    r('488b3d','panel');host('gtk_widget_realize')
    r('488b3d','panel');host('gtk_widget_get_window')
    h('4889c6');r('488b3d','im');host('gtk_im_context_set_client_window')
    call('refresh')
    r('488b3d','window');host('gtk_widget_show_all')
    host('gtk_main')
    r('488b3d','im');host('g_object_unref')
    h('31c0 5b c3')
    L('no_display');h('b802000000 5b c3')
    L('detach');r('488b3d','im');h('31f6');host('gtk_im_context_set_client_window','ff25')
    L('quit');host('gtk_main_quit','ff25')
    L('focus');h('53');r('488b3d','im');host('gtk_im_context_focus_in');h('31c0 5b c3')
    L('blur');h('53 31c0');r('8905','drag');r('488b3d','im');host('gtk_im_context_reset')
    r('488b3d','im');host('gtk_im_context_focus_out');h('31c0 5b c3')
    L('release');r('488b3d','im');host('gtk_im_context_filter_keypress','ff25')
    L('surround');h('53');r('488d35','text');r('8b15','length');r('8b0d','cursor')
    host('gtk_im_context_set_surrounding');h('b801000000 5b c3')
    L('delete_request');h('53 56 52');call('snapshot');h('5a 5e');r('488d3d','state');call('erase')
    h('85c0');r('0f84','refused_delete');call('success');h('85c0');r('0f88','delete_rollback');h('b801000000');jump('refused_delete')
    L('delete_rollback');h('31c0')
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
    L('edit');h('53 4154 4155 4889f3 4989d4 4989cd 4150 4151');call('snapshot');h('4159 4158 4c89e9 4c89e2 4889de');r('488d3d','state');call('adapter')
    h('4885c0');r('0f88','edit_fail');call('success');jump('edit_done')
    L('edit_fail');call('reject')
    L('edit_done');h('415d 415c 5b c3')
    L('success');h('53');call('reset_goal');call('refresh');h('4885c0');r('0f88','edit_restore')
    r('48ff05','epoch');h('31c0 5b c3')
    L('edit_restore');call('restore');call('reset_goal');call('refresh');call('reject');h('48c7c0eaffffff 5b c3')
    L('reject');r('488b3d','panel');host('gtk_widget_error_bell','ff25')
    L('paste_error');jump('reject')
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
    for key,tag in [(0xff0d,'newline'),(0xff8d,'newline'),(0xff08,'back'),(0xffff,'del'),(0xff50,'home'),(0xff57,'end'),(0xff52,'up'),(0xff54,'down'),(0xff51,'prev'),(0xff53,'next'),(0xff1b,'cancel')]:
        h('4181fc'+imm(key));r('0f84',tag)
    L('pass');h('31c0');jump('key_ret')
    L('handled');h('b801000000')
    L('key_ret');h('415d 415c 5b c3')
    L('close');r('488b3d','window');host('gtk_widget_destroy');jump('handled')
    for label,op in [('back',4),('del',5),('cancel',2)]:
        L(label);h('be'+imm(op));jump('simple')
    L('simple');h('31d2 31c9 4531c0 4531c9');call('edit');jump('handled')
    L('newline');r('488d35','lf');call('commit');jump('handled')
    L('all');r('448b05','length');h('4531c9');jump('select')
    L('home');h('4531c0');jump('point')
    L('end');r('448b05','length');jump('point')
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
    pane.append(a,host)
    for name,s in strings.items():
        L(name);a.b.extend(s.encode()+b'\0')
    while len(a.b)%16: h('00')
    surrounding.append(a,rows[288][2])
    pane.assets(a,rows)
    return pack(a,imports,slots)

if __name__=='__main__':
    out=Path(sys.argv[2])
    out.write_bytes(build(Path(sys.argv[1])))
    out.chmod(0o755)
