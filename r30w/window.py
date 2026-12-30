"""External literal x86-64 Xlib host construction, no GTK/Pango/Cairo."""
import sys
from pathlib import Path
from x11_elf import pack
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'r30q'),str(ROOT/'r24a')]
from build import records
from byte_layout import Image,imm
import xpane

def build(path,clip=None):
 rows=records(Path(path).read_bytes());modern=all(i in rows for i in (301,302,303))
 a=Image();h,L,r=a.h,a.label,a.rel;imports=[]
 def host(name,op='ff15'):
  if name not in imports:imports.append(name)
  r(op,'@'+name)
 def call(name):r('e8',name)
 def jump(name):r('e9',name)
 def cc(op,name):r('0f'+op,name)
 slots={'window':0,'display':8,'visual':16,'im':24,'ic':32,'gc':40,'epoch':48,'wm_delete':56,'wm_protocols':64,'drag':72,'depth':76,'screen':80,'closing':84,'root_window':88,'xim_mask':96,'x_error':104,
        'state':128,'length':128,'cursor':132,'anchor':136,'plen':140,'pc':144,'text':148,'pre':1172,
        'event':0x900,'keysym':0x9c0,'lookup_status':0x9c8,'key_time':0x9d0,'input':0xa00,'size_hints':0xe20}
 slots.update(xpane.slots)
 if clip:
  assert not set(slots)&set(clip.slots)
  slots.update(clip.slots)
 strings={'title':'Project Zero Native X11','empty':'','wm_name':'WM_DELETE_WINDOW','wm_protocols_name':'WM_PROTOCOLS',
          'xim_style':'inputStyle','xim_client':'clientWindow','xim_focus':'focusWindow','xim_filter':'filterEvents','lf':'\n'}
 # SysV glibc entry point.
 h('31ed 4989d1 5e 4889e2 4883e4f0 50 54 4531c0 31c9')
 r('488d3d','main');host('__libc_start_main');h('0f0b')
 L('main');h('53')
 h('31ff');r('488d35','empty');host('setlocale')
 h('31ff');host('XOpenDisplay');h('4885c0');cc('84','no_display');r('488905','display')
 r('488d3d','xerror');host('XSetErrorHandler')
 r('488b3d','display');host('XDefaultScreen');r('8905','screen')
 r('488b3d','display');r('8b35','screen');host('XRootWindow');r('488905','root_window')
 r('488b3d','display');r('8b35','screen');host('XDefaultVisual');r('488905','visual');h('4885c0');cc('84','close_error')
 # RGBX TrueColor visual only. XVisual masks are LP64 unsigned longs.
 h('48817818 0000ff00');cc('85','close_error');h('48817820 00ff0000');cc('85','close_error');h('48817828 ff000000');cc('85','close_error')
 r('488b3d','display');r('8b35','screen');host('XDefaultDepth');r('8905','depth')
 h('83f818');cc('84','create_window');h('83f820');cc('85','close_error')
 L('create_window')
 # XCreateSimpleWindow(d,root,0,0,560,192,0,0,background)
 h('4883ec20 48c7042400000000 48c744240800000000 48c7442410f4f8f200')
 r('488b3d','display');r('488b35','root_window');h('31d2 31c9 41b830020000 41b9c0000000');host('XCreateSimpleWindow');h('4883c420 4885c0');cc('84','close_error');r('488905','window')
 r('488b3d','display');r('488b35','window');r('488d15','title');host('XStoreName')
 # Size bounds: min160x96 max1024x256 (viewport limits).
 r('488d05','size_hints');h('48c70030000000 c74018a0000000 c7401c60000000 c7402000040000 c7402400010000')
 r('488b3d','display');r('488b35','window');r('488d15','size_hints');host('XSetWMNormalHints')
 # Key, button, motion, exposure, configure, focus, property events.
 r('488b3d','display');r('488b35','window');h('ba4f806200');host('XSelectInput')
 r('488b3d','display');r('488d35','wm_name');h('31d2');host('XInternAtom');r('488905','wm_delete')
 r('488b3d','display');r('488d35','wm_protocols_name');h('31d2');host('XInternAtom');r('488905','wm_protocols')
 r('488b3d','display');r('488b35','window');r('488d15','wm_delete');h('b901000000');host('XSetWMProtocols')
 r('488b3d','display');r('488b35','window');h('31d2 31c9');host('XCreateGC');r('488905','gc');h('4885c0');cc('84','destroy_error')
 h('b830020000');r('8905','width');h('b8c0000000');r('8905','height');call('reset_goal')
 call('xim_setup')
 if clip:
  call('clip_init');h('4885c0');cc('88','cleanup_error')
 call('refresh');h('4885c0');cc('88','cleanup_error')
 r('488b3d','display');r('488b35','window');host('XMapWindow')
 r('488b3d','display');host('XFlush')
 L('event_loop')
 r('8b05','closing');h('85c0');cc('85','cleanup')
 r('488b3d','display');r('488d35','event');host('XNextEvent')
 r('488d3d','event');h('31f6');host('XFilterEvent');h('85c0');cc('85','event_loop')
 r('488d3d','event');h('8b07')
 for typ,label in [(2,'key'),(3,'release'),(4,'button'),(5,'button_up'),(6,'motion'),(9,'focus'),(10,'blur'),(12,'expose'),(22,'configure'),(33,'client'),(17,'destroy_event'),(34,'mapping')]:
  h('83f8'+format(typ,'02x'));cc('84','dispatch_'+label)
 if clip:
  for typ,label in [(30,'clip_request'),(31,'clip_notify'),(29,'clip_clear')]:
   h('83f8'+format(typ,'02x'));cc('84','dispatch_'+label)
 jump('event_loop')
 for label in ['key','release','button','button_up','motion','focus','blur','expose','configure','client','destroy_event','mapping']+(['clip_request','clip_notify','clip_clear'] if clip else []):
  L('dispatch_'+label);call(label);jump('event_loop')
 L('cleanup');r('8b1d','x_error');jump('cleanup_run')
 L('cleanup_error');h('bb03000000')
 L('cleanup_run');call('xim_destroy')
 r('488b3d','display');r('488b35','gc');host('XFreeGC')
 r('488b3d','display');r('488b35','window');h('4885f6');cc('84','close_run');host('XDestroyWindow');jump('close_run')
 L('destroy_error');h('bb03000000');r('488b3d','display');r('488b35','window');host('XDestroyWindow');jump('close_run')
 L('close_error');h('bb03000000')
 L('close_run');r('488b3d','display');host('XCloseDisplay');r('0b1d','x_error');h('89d8 5b c3')
 L('no_display');h('b802000000 5b c3')
 L('quit');h('b801000000');r('8905','closing');h('c3')
 # XErrorEvent LP64 fields: code32/request33. Ignore only stale Window
 # during clipboard property response and SendEvent. All others fail closed.
 L('xerror');h('807e2003');cc('85','fatal_xerror')
 h('807e2112');cc('84','xerror_done');h('807e2119');cc('84','xerror_done')
 L('fatal_xerror');h('b803000000');r('8905','x_error');r('8905','closing')
 L('xerror_done');h('31c0 c3')
 L('mapping');host('XRefreshKeyboardMapping','ff25')
 L('destroy_event');h('31c0');r('488905','window');jump('quit')
 L('client')
 h('488b4728');r('483b05','wm_protocols');cc('85','ignore_event');h('837f3020');cc('85','ignore_event');h('488b4738');r('483b05','wm_delete');cc('85','ignore_event');jump('quit')
 L('ignore_event');h('c3')
 L('expose');jump('present')
 # ConfigureNotify width56, height60; bounds clamped for stable pixel spans.
 L('configure');h('53 8b4738 8b4f3c baa0000000 39d0 0f42c2 ba00040000 39d0 0f47c2 ba60000000 39d1 0f42ca ba00010000 39d1 0f47ca')
 r('3b05','width');cc('85','configure_set');r('3b0d','height');cc('84','configure_done')
 L('configure_set');r('8905','width');r('890d','height')
 call('refresh')
 L('configure_done');h('5b c3')
 # Native RGBX canvas -> X11 ZPixmap. Clear XImage.data before destroy.
 L('present');h('53 4883ec20')
 r('8b05','width');h('48890424 6bc004 4889442418')
 r('8b05','height');h('4889442408 48c744241020000000')
 r('488b3d','display');r('488b35','visual');r('8b15','depth');h('b902000000 4531c0');r('4c8d0d','canvas')
 host('XCreateImage');h('4885c0');cc('84','present_fail');h('4889c3')
 h('837b1800');cc('85','image_fail');h('837b3020');cc('85','image_fail')
 h('48817b380000ff00');cc('85','image_fail');h('48817b4000ff0000');cc('85','image_fail');h('48817b48ff000000');cc('85','image_fail')
 r('8b05','width');h('6bc004 39432c');cc('85','image_fail')
 h('48c7042400000000 48c744240800000000');r('8b05','width');h('4889442410');r('8b05','height');h('4889442418')
 r('488b3d','display');r('488b35','window');r('488b15','gc');h('4889d9 4531c0 4531c9');host('XPutImage')
 h('48c7431000000000 4889df');host('XDestroyImage')
 r('488b3d','display');host('XFlush');h('31c0 4883c420 5b c3')
 L('image_fail');h('48c7431000000000 4889df');host('XDestroyImage')
 L('present_fail');h('48c7c0eaffffff 4883c420 5b c3')
 # Native edit transactions; same rollback/epoch semantics as R30-V.
 L('commit');h('4889f1 4889fa be01000000 4531c0 4531c9');jump('edit')
 L('edit');h('53 4154 4155 4889f3 4989d4 4989cd 4150 4151');call('snapshot');h('4159 4158 4c89e9 4c89e2 4889de');r('488d3d','state');call('adapter')
 h('4885c0');cc('88','edit_fail');call('success');jump('edit_done')
 L('edit_fail');call('reject');h('48c7c0eaffffff')
 L('edit_done');h('415d 415c 5b c3')
 L('success');h('53');call('reset_goal');call('refresh');h('4885c0');cc('88','edit_restore');r('48ff05','epoch');h('31c0 5b c3')
 L('edit_restore');call('restore');call('reset_goal');call('refresh');call('reject');h('48c7c0eaffffff 5b c3')
 L('reject');r('488b3d','display');h('31f6');host('XBell','ff25')
 L('apply_geo');h('53');call('snapshot')
 r('448b05','out_cursor');r('448b0d','out_anchor');r('488d3d','state');h('be03000000 31d2 31c9');call('adapter')
 h('4885c0');cc('88','apply_fail');call('record_geometry');call('refresh');h('4885c0');cc('88','apply_restore');r('48ff05','epoch');h('31c0 5b c3')
 L('apply_restore');call('restore');call('reset_goal');call('refresh')
 L('apply_fail');call('reject');h('48c7c0eaffffff 5b c3')
 # Native hit test: XButtonEvent and XMotionEvent x64/y68/state80.
 L('button');h('837f5404');cc('84','wheel_up');h('837f5405');cc('84','wheel_down');h('837f5401');cc('85','ignore_event')
 h('b801000000');r('8905','drag');h('8b7750 83e601');jump('pointer')
 L('motion');r('8b05','drag');h('85c0');cc('84','ignore_event');h('f7475000010000');cc('84','ignore_event');h('be01000000')
 L('pointer');h('53 8b4744 99 b930000000 f7f9 89c1 8b5740 83ea0c bf05000000');call('geo')
 h('4885c0');cc('88','pointer_done');call('apply_geo')
 L('pointer_done');h('5b c3')
 L('button_up');h('837f5401');cc('85','ignore_event');h('31c0');r('8905','drag');h('c3')
 L('wheel_up');r('8b05','scroll_line');h('85c0');cc('84','ignore_event');h('ffc8');jump('wheel')
 L('wheel_down');r('8b05','scroll_line');h('ffc0')
 L('wheel');h('53');r('8b1d','scroll_line');r('8905','scroll_line')
 h('bf06000000 31f6 31d2 31c9');call('geo');h('4885c0');cc('88','wheel_restore')
 call('record_geometry');call('paint');h('4885c0');cc('89','wheel_done')
 L('wheel_restore');r('891d','scroll_line');h('bf06000000 31f6 31d2 31c9');call('geo');h('4885c0');cc('88','wheel_done');call('record_geometry');call('paint')
 L('wheel_done');h('5b c3')
 # Standard XIM commit path. PreeditNothing does not claim preedit callbacks.
 L('xim_setup');h('53');host('XSupportsLocale');h('85c0');cc('84','xim_setup_done');r('488d3d','empty');host('XSetLocaleModifiers')
 r('488b3d','display');h('31f6 31d2 31c9');host('XOpenIM');r('488905','im');h('4885c0');cc('84','xim_setup_done')
 # XCreateIC(im, XNInputStyle, 0x408, XNClientWindow,w,XNFocusWindow,w,NULL).
 h('4883ec10');r('488b05','window');h('48890424 48c744240800000000')
 r('488b3d','im');r('488d35','xim_style');h('ba08040000');r('488d0d','xim_client');r('4c8b05','window');r('4c8d0d','xim_focus');h('31c0');host('XCreateIC')
 h('4883c410');r('488905','ic');h('4885c0');cc('84','xim_setup_done')
 # Required XIM protocol events are unioned into the existing XSelectInput.
 h('4889c7');r('488d35','xim_filter');r('488d15','xim_mask');h('31c9 31c0');host('XGetICValues');h('4885c0');cc('85','xim_setup_done')
 r('488b3d','display');r('488b35','window');r('488b15','xim_mask');h('4881ca4f806200');host('XSelectInput')
 L('xim_setup_done');h('31c0 5b c3')
 L('xim_destroy');h('53');r('488b3d','ic');h('4885ff');cc('84','xim_destroy_im');host('XDestroyIC')
 L('xim_destroy_im');r('488b3d','im');h('4885ff');cc('84','xim_destroy_done');host('XCloseIM')
 L('xim_destroy_done');h('31c0 5b c3')
 L('xim_geometry');h('c3')
 L('focus');r('488b3d','ic');h('4885ff');cc('84','ignore_event');host('XSetICFocus','ff25')
 L('blur');h('31c0');r('8905','drag');r('488b3d','ic');h('4885ff');cc('84','ignore_event');host('XUnsetICFocus','ff25')
 L('release');h('c3')
 # Keyboard event consumes native XIM UTF8 commits. Ctrl shortcuts use
 # keymap group-zero keysymbol, independent of current Bangla XKB group.
 L('key');h('53 4154 4155 4889fb 448b6f50 488b4738');r('488905','key_time')
 h('41f7c504000000');cc('84','lookup')
 h('4889df 31f6');host('XLookupKeysym');h('83c820 4189c4')
 for c,tag in [('q','ctrl_q'),('a','ctrl_a')]+([('x','ctrl_x'),('c','ctrl_c'),('v','ctrl_v')] if clip else []):
  h('4183fc'+format(ord(c),'02x'));cc('84',tag)
 jump('lookup')
 L('ctrl_q');call('quit');jump('key_done')
 L('ctrl_a');r('448b05','length');h('4531c9');jump('key_select')
 if clip:
  for n,cut in [('ctrl_c',0),('ctrl_x',1)]:
   L(n);h('bf'+imm(cut));r('488b35','key_time');call('clip_copy');jump('key_done')
  L('ctrl_v');r('488b3d','key_time');call('clip_paste');jump('key_done')
 L('lookup');h('31c0');r('488905','keysym');r('8905','lookup_status');r('488b3d','ic');h('4885ff');cc('84','fallback_lookup')
 h('4889de');r('488d15','input');h('b900040000');r('4c8d05','keysym');r('4c8d0d','lookup_status')
 host('Xutf8LookupString');h('85c0');cc('88','lookup_error');h('3d00040000');cc('87','lookup_error')
 r('448b25','keysym');r('8b0d','lookup_status');h('83f901');cc('84','key_done')
 h('85c0');cc('84','special')
 # Ordinary XIM payload begins printable, unlike special-key control bytes.
 r('488d3d','input');h('803f20');cc('82','special');h('803f7f');cc('84','special')
 h('89c6');call('commit');jump('key_done')
 # No XIC: obtain keysym through XLookupString; explicitly encode Unicode.
 L('fallback_lookup')
 h('4889df');r('488d35','input');h('ba00040000');r('488d0d','keysym');h('4531c0');host('XLookupString')
 r('448b25','keysym');h('4489e0 83f820');cc('82','special');h('3d7e000000');cc('86','emit_utf8')
 h('3da0000000');cc('82','special');h('3dff000000');cc('86','emit_utf8')
 h('89c1 81e1000000ff 81f900000001');cc('85','special');h('25ffffff00')
 h('3d00001100');cc('83','key_done');h('3d00d80000');cc('82','emit_utf8');h('3d00e00000');cc('82','key_done')
 L('emit_utf8');h('41f7c504000000');cc('85','key_done')
 r('488d3d','input');h('3d80000000');cc('83','utf8_two')
 h('8807 be01000000');jump('encoded')
 L('utf8_two');h('3d00080000');cc('83','utf8_three')
 h('89c1 c1e906 80c9c0 880f 243f 0c80 884701 be02000000');jump('encoded')
 L('utf8_three');h('3d00000100');cc('83','utf8_four')
 h('89c1 c1e90c 80c9e0 880f 89c1 c1e906 80e13f 80c980 884f01 243f 0c80 884702 be03000000');jump('encoded')
 L('utf8_four');h('89c1 c1e912 80c9f0 880f 89c1 c1e90c 80e13f 80c980 884f01 89c1 c1e906 80e13f 80c980 884f02 243f 0c80 884703 be04000000')
 L('encoded');call('commit');jump('key_done')
 L('lookup_error');call('reject');jump('key_done')
 L('special')
 for key,tag in [(0xff0d,'key_lf'),(0xff8d,'key_lf'),(0xff08,'back'),(0xffff,'del'),(0xff50,'home'),(0xff57,'end'),(0xff52,'up'),(0xff54,'down'),(0xff51,'prev'),(0xff53,'next'),(0xff1b,'cancel')]:
  h('4181fc'+imm(key));cc('84',tag)
 jump('key_done')
 L('key_lf');r('488d3d','lf');h('be01000000');call('commit');jump('key_done')
 for name,op in [('back',4),('del',5),('cancel',2)]:
  L(name);h('be'+imm(op));jump('key_simple')
 L('key_simple');h('31d2 31c9 4531c0 4531c9');call('edit');jump('key_done')
 L('home');h('4531c0');jump('point')
 L('end');r('448b05','length')
 L('point');h('4589c1 41f6c501');cc('84','key_select');r('448b0d','anchor')
 L('key_select');h('be03000000 31d2 31c9');call('edit');jump('key_done')
 for name,op in [('prev',1),('next',2),('up',3),('down',4)]:
  L(name);h('bf'+imm(op));jump('navigate')
 L('navigate');h('4489ee 83e601 31d2 31c9');call('geo');h('4885c0');cc('88','key_done');call('apply_geo')
 L('key_done');h('31c0 415d 415c 5b c3')
 xpane.append(a,host,modern)
 if clip:clip.append(a,host)
 for name,s in strings.items():L(name);a.b.extend(s.encode()+b'\0')
 while len(a.b)%16:h('00')
 L('adapter');a.b.extend(rows[288][2])
 xpane.assets(a,rows,modern)
 return pack(a,imports,slots)
if __name__=='__main__':
 clip=None
 if len(sys.argv)>3:
  sys.path.insert(0,sys.argv[3]);import clipboard as clip
 out=Path(sys.argv[2]);out.write_bytes(build(Path(sys.argv[1]),clip));out.chmod(0o755)
