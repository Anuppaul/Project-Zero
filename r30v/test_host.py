"""Independent file-level checks for the GTK desktop ELF."""
from pathlib import Path
import os
import struct
import subprocess
import sys

if not __debug__:
    raise SystemExit('Assertions required')
exe=Path(sys.argv[1]).resolve()
raw=exe.read_bytes()
assert raw[:7]==bytes.fromhex('7f454c46020101') and struct.unpack_from('<HH',raw,16)==(2,62)
entry,ph=struct.unpack_from('<QQ',raw,24)
stride,count=struct.unpack_from('<HH',raw,54)
assert stride==56 and count==9
headers=[struct.unpack_from('<II6Q',raw,ph+i*stride) for i in range(count)]
loads=[h for h in headers if h[0]==1]
assert [h[1] for h in loads]==[4,5,4,6]
assert loads[1][3]==entry
assert all(h[2]+h[5]<=len(raw) and h[5]<=h[6] and h[3]-h[2]==0x400000 for h in loads)
assert all(x[3]+x[6]<=y[3] for x,y in zip(loads,loads[1:]))
def segment(kind):
    h,=[h for h in headers if h[0]==kind]
    return h
def body(h):
    return raw[h[2]:h[2]+h[5]]
assert segment(0x6474e551)[1]==6
assert body(segment(3))==b'/lib64/ld-linux-x86-64.so.2\0'
relro=segment(0x6474e552)
assert relro[3]==loads[3][3] and relro[6]==4096
tags=list(struct.iter_unpack('<QQ',body(segment(2))))
assert tags[-1]==(0,0)
d=dict(tags)
strings=raw[d[5]-0x400000:d[5]-0x400000+d[10]]
names={strings[v:].split(b'\0')[0] for k,v in tags if k==1}
assert names=={b'libgtk-3.so.0',b'libgdk-3.so.0',b'libgobject-2.0.so.0',b'libglib-2.0.so.0',b'libc.so.6',b'libcairo.so.2'}
symbols=raw[d[6]-0x400000:d[6]-0x400000+(d[8]//24+1)*24]
for off in range(24,len(symbols),24):
    nameoff=struct.unpack_from('<I',symbols,off)[0]
    name=strings[nameoff:].split(b'\0',1)[0]
    assert not name.startswith((b'pango_',b'gtk_label_',b'gtk_render_insertion_cursor'))
assert d[9]==24 and d[11]==24 and 24 in d
rel=d[7]-0x400000
for i,(offset,info,add) in enumerate(struct.iter_unpack('<QQq',raw[rel:rel+d[8]])):
    assert relro[3]<=offset<=relro[3]+relro[6]-8
    assert info==((i+1)<<32)|6 and add==0
# New data assets are in the separate R/NX segment; code is RX.
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r30q'))
from build import records
table=records((Path(__file__).resolve().parent/'expanded.pzc').read_bytes())
assert all(table[k][2] in body(loads[2]) for k in (133,177,299))
assert all(table[k][2] not in body(loads[1]) for k in (177,299)) # legacy ID288 contains an immutable ID133 copy
assert all(table[k][2] in body(loads[1]) for k in (135,288,298,300,293,295,296,297))
env=dict(PATH='/usr/bin:/bin',LC_ALL='C.UTF-8',GDK_BACKEND='x11',NO_AT_BRIDGE='1')
result=subprocess.run([exe],capture_output=True,timeout=6,env=env)
assert result.returncode==2 and not result.stdout and not result.stderr
print('PASS host ELF layout, 6 explicit library imports,',d[8]//24,'relocations, no-display refusal')
