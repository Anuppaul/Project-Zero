"""External X11 clear-to-first-row-region-change observer, 24-bit Xvfb only."""
import ctypes as c,sys,tempfile,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'r17'))
from scale import xdo,window,population
x=c.CDLL('libX11.so.6')
ptr=c.c_void_p
x.XOpenDisplay.restype=ptr
display=ptr(x.XOpenDisplay(None))
assert display.value
x.XGetImage.restype=ptr
class Image(c.Structure):
    _fields_=[('header',c.c_int*4),('data',ptr),('abi',c.c_int*6),('bpp',c.c_int)]
def region(w):
    image=ptr(x.XGetImage(display,c.c_ulong(int(w)),300,160,160,75,c.c_ulong(-1),2))
    assert image.value
    try:
        v=c.cast(image,c.POINTER(Image)).contents
        assert v.bpp==32 and v.abi[5]==640
        return c.string_at(v.data,640*75)
    finally:
        x.XDestroyImage(image)
print('build,trial,first_change_ms')
with population(256),tempfile.TemporaryFile() as log:
    for rev in ['r18','r19b']:
        with window(root/rev/'resources',log) as (p,w,_):
            xdo('mousemove','--window',w,70,130,'click',1)
            time.sleep(1.6)
            xdo('key','ctrl+f')
            time.sleep(.5)
            for i in range(5):
                xdo('type','--delay',0,'zzzzzmissing')
                time.sleep(.45)
                xdo('key','ctrl+a')
                time.sleep(.12)
                blank=region(w)
                time.sleep(.03)
                assert blank==region(w)
                start=time.monotonic_ns()
                xdo('key','--delay',0,'BackSpace')
                while region(w)==blank:
                    assert time.monotonic_ns()-start<1000000000
                    time.sleep(.002)
                print(rev,i,round((time.monotonic_ns()-start)/1e6,3),sep=',',flush=True)
                time.sleep(.4)
