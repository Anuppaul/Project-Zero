"""Independent input paths must emit identical bitmaps from the native renderer."""
import struct,subprocess as sp,sys
from pathlib import Path
folder=Path(sys.argv[1])
def op(n,t=''):
    b=t.encode();return struct.pack('<4I',n,len(b),len(b) if n==0 else 0,0)+b
def state(events):
    return sp.check_output([folder/'ime-edit'],input=events,timeout=4)
def image(events):
    return sp.check_output([folder/'ime-card'],input=state(events),timeout=4)
en=op(1,'Project Zero')
bn=op(0,'বাংলা')
both=image(en+bn)
assert both[:2]==b'BM' and struct.unpack_from('<ii',both,18)==(384,-128)
assert len(both)==54+384*128*4
blank=image(b'')
assert blank[54:]==bytes.fromhex('f1f7fb00')*(384*128)
split=54+64*384*4
assert both[:split]==image(en)[:split]!=blank[:split]
assert both[split:]==image(bn)[split:]!=blank[split:]
assert image(en+bn+op(2))==image(en)
assert image(bn+op(6))==image(op(1,'বাংলা'))
assert image(op(1,'Aকি')+op(4))==image(op(1,'A'))
for v in [bytes(2067),bytes(2069),b'\xff'*2068,state(op(1,'a'*257)),state(op(1,'a\nb'))]:
    p=sp.run([folder/'ime-card'],input=v,capture_output=True,timeout=3)
    assert p.returncode==1 and p.stdout==b''
# Only the encoding is changed for the documentation preview.
png=sp.check_output(['ffmpeg','-v','error','-i','pipe:0','-frames:v','1','-threads','1','-f','image2pipe','-vcodec','png','pipe:1'],input=both,timeout=6)
Path(sys.argv[2]).write_bytes(png)
print('Integration: IME state, shaping, raster and BMP consumer passed')
