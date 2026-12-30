"""External relocation and literal x86-64 X11 clipboard callbacks (no GTK)."""
from byte_layout import imm
slots={
 'clip_atom':0x156000,'clip_utf8':0x156008,'clip_targets':0x156010,
 'clip_timeatom':0x156018,'clip_integer':0x156020,'clip_atomtype':0x156028,
 'clip_prop':0x156030,'clip_textatom':0x156038,'clip_mime':0x156040,
 'clip_owner_time':0x156048,'clip_bytes':0x156050,'clip_owned':0x156054,
 'clip_pending':0x156058,'clip_when':0x156060,'clip_epoch':0x156068,
 'clip_data':0x156080,
}
def append(a,host):
 h,L,r=a.h,a.label,a.rel
 def call(name):r('e8',name)
 def j(name):r('e9',name)
 def retneg():h('48c7c0eaffffff c3')
 L('clip_init');h('53')
 for dest,name in [('clip_atom','CLIPBOARD'),('clip_utf8','UTF8_STRING'),('clip_targets','TARGETS'),
                   ('clip_timeatom','TIMESTAMP'),('clip_integer','INTEGER'),('clip_atomtype','ATOM'),
                   ('clip_prop','PROJECT_ZERO_SELECTION'),('clip_textatom','TEXT'),('clip_mime','text/plain;charset=utf-8')]:
  r('488b3d','display');r('488d35','clip_name_'+dest);h('31d2');host('XInternAtom')
  h('4885c0');r('0f84','clip_init_bad');r('488905',dest)
 h('31c0 5b c3')
 L('clip_init_bad');h('5b');retneg()
 # Copy or cut selected committed bytes. Claim ownership before cut.
 L('clip_copy');h('53 4154 4155 4156 4157 4189fc 4989f5')
 r('8b05','cursor');r('8b15','anchor');h('39d0');r('0f84','clip_copy_done');r('0f82','clip_ordered');h('92')
 L('clip_ordered');h('4189c6 29c2 4189d7')
 h('4181ff00040000');r('0f87','clip_copy_bad')
 r('488b3d','display');r('488b35','clip_atom');r('488b15','window');h('4c89e9');host('XSetSelectionOwner')
 r('488b3d','display');r('488b35','clip_atom');host('XGetSelectionOwner')
 r('483b05','window');r('0f85','clip_copy_bad')
 r('488d35','text');h('4c01f6');r('488d3d','clip_data');h('4489f9 f3a4')
 r('44893d','clip_bytes');r('4c892d','clip_owner_time');h('b801000000');r('8905','clip_owned')
 h('4585e4');r('0f84','clip_copy_done')
 h('be01000000 31d2 31c9 4531c0 4531c9');call('edit');j('clip_copy_ret')
 L('clip_copy_bad');h('48c7c0eaffffff');j('clip_copy_ret')
 L('clip_copy_done');h('31c0')
 L('clip_copy_ret');h('415f 415e 415d 415c 5b c3')
 L('clip_clear');h('488b4728');r('483b05','clip_atom');r('0f85','clip_clear_done')
 h('8b4730');r('2b05','clip_owner_time');r('0f88','clip_clear_done')
 h('31c0');r('8905','clip_owned');r('8905','clip_bytes')
 L('clip_clear_done');h('31c0 c3')
 # Request UTF8 asynchronously; correlate event time and editor epoch.
 L('clip_paste');h('53 4889fb 4885db');r('0f84','clip_paste_bad')
 r('8b05','clip_pending');h('85c0');r('0f85','clip_paste_bad')
 r('488b05','epoch');r('488905','clip_epoch');r('48891d','clip_when')
 h('b801000000');r('8905','clip_pending')
 r('488b3d','display');r('488b35','window');r('488b15','clip_prop');host('XDeleteProperty')
 r('488b3d','display');r('488b35','clip_atom');r('488b15','clip_utf8');r('488b0d','clip_prop');r('4c8b05','window');h('4989d9');host('XConvertSelection')
 r('488b3d','display');host('XFlush');h('31c0 5b c3')
 L('clip_paste_bad');h('5b');retneg()
 # Respond to SelectionRequest; always send SelectionNotify.
 L('clip_request');h('53 4154 4155 4156 4157 4881ec00010000 4889fb')
 h('4889e7 31c0 b918000000 f348ab c704241f000000')
 r('488b05','display');h('4889442418')
 for src,dst in [(40,32),(48,40),(56,48),(72,64)]:
  h('488b43'+f'{src:02x}'+' 48894424'+f'{dst:02x}')
 r('8b05','clip_owned');h('85c0');r('0f84','clip_send')
 h('488b4320');r('483b05','window');r('0f85','clip_send')
 h('488b4330');r('483b05','clip_atom');r('0f85','clip_send')
 h('4c8b6340 4d85e4');r('0f85','clip_property');h('4c8b6338')
 L('clip_property');h('4d85e4');r('0f84','clip_send')
 h('488b4338');r('483b05','clip_targets');r('0f84','clip_give_targets')
 r('483b05','clip_timeatom');r('0f84','clip_give_time')
 r('483b05','clip_utf8');r('0f84','clip_give_text')
 r('483b05','clip_textatom');r('0f84','clip_give_text')
 r('483b05','clip_mime');r('0f85','clip_send')
 L('clip_give_text');r('4c8d2d','clip_data');r('448b35','clip_bytes');r('4c8b3d','clip_utf8');h('41b808000000');j('clip_change')
 L('clip_give_targets')
 for i,n in enumerate(['clip_targets','clip_timeatom','clip_utf8','clip_textatom','clip_mime']):
  r('488b05',n);h('48898424'+imm(192+i*8))
 h('4c8dac24c0000000 41be05000000');r('4c8b3d','clip_atomtype');h('41b820000000');j('clip_change')
 L('clip_give_time');r('4c8d2d','clip_owner_time');h('41be01000000');r('4c8b3d','clip_integer');h('41b820000000')
 L('clip_change');r('488b3d','display');h('488b7328 4c89e2 4c89f9 4531c9 4156 4155');host('XChangeProperty');h('4883c410 4c89642438')
 L('clip_send');r('488b3d','display');h('488b7328 31d2 31c9 4989e0');host('XSendEvent')
 r('488b3d','display');host('XFlush')
 h('31c0 4881c400010000 415f 415e 415d 415c 5b c3')
 # Receive property. Exact UTF8 type, 8-bit format, bounded items,
 # no trailing data and original editor epoch required.
 L('clip_notify');h('53 4154 4155 4156 4157 4883ec70 4889fb')
 r('8b05','clip_pending');h('85c0');r('0f84','clip_notify_done')
 h('488b4320');r('483b05','window');r('0f85','clip_notify_done')
 h('488b4328');r('483b05','clip_atom');r('0f85','clip_notify_done')
 h('488b4330');r('483b05','clip_utf8');r('0f85','clip_notify_done')
 h('488b4340');r('483b05','clip_when');r('0f85','clip_notify_done')
 h('31c0');r('8905','clip_pending')
 h('488b4338');r('483b05','clip_prop');r('0f85','clip_notify_done')
 h('31c0 4889442430 4889442438 4889442440 4889442448 4889442450')
 r('488b05','clip_utf8');h('48890424')
 for off,i in [(48,8),(56,16),(64,24),(72,32),(80,40)]:
  h('488d4424'+f'{off:02x}'+' 48894424'+f'{i:02x}')
 r('488b3d','display');r('488b35','window');r('488b15','clip_prop');h('31c9 41b801010000 41b901000000')
 host('XGetWindowProperty')
 h('85c0');r('0f85','clip_free')
 h('488b442430');r('483b05','clip_utf8');r('0f85','clip_free')
 h('837c243808');r('0f85','clip_free')
 h('48837c244800');r('0f85','clip_free')
 h('488b742440 4885f6');r('0f84','clip_free')
 h('4881fe00040000');r('0f87','clip_free')
 h('488b7c2450 4885ff');r('0f84','clip_free')
 r('488b05','clip_epoch');r('483b05','epoch');r('0f85','clip_free');call('commit')
 L('clip_free');h('488b7c2450 4885ff');r('0f84','clip_delete');host('XFree')
 L('clip_delete');r('488b3d','display');r('488b35','window');r('488b15','clip_prop');host('XDeleteProperty')
 L('clip_notify_done');h('31c0 4883c470 415f 415e 415d 415c 5b c3')
 for dest,name in [('clip_atom','CLIPBOARD'),('clip_utf8','UTF8_STRING'),('clip_targets','TARGETS'),('clip_timeatom','TIMESTAMP'),('clip_integer','INTEGER'),('clip_atomtype','ATOM'),('clip_prop','PROJECT_ZERO_SELECTION'),('clip_textatom','TEXT'),('clip_mime','text/plain;charset=utf-8')]:
  L('clip_name_'+dest);a.b.extend(name.encode()+b'\0')
