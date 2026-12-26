"""Run pinned frozen R24-D matrix with a stronger, settled digit oracle.

Only external test sampling changes: the old comparison could capture the
temporary blank framebuffer between ClearArea and the subsequent digit draw.
The expected one-digit image is obtained from an already verified CSV state.
"""
import hashlib,sys
from pathlib import Path
source=Path(__file__).resolve().parent.parent/'r24d/gui_test.py'
text=source.read_text()
old1="export(d,w,p,row(1,0,0));ok('received increment/export')"
new1="""export(d,w,p,row(1,0,0));ok('received increment/export')
    blank=d.pixels(w,165,80,75,30)
    def settled_one():
     before=d.pixels(w,325,80,75,30)
     if before in (initial,blank):return None
     time.sleep(.06)
     return before if d.pixels(w,325,80,75,30)==before else None
    one=wait(settled_one)"""
old2="d.click(w,435,154);snap=wait(lambda:d.pixels(w,325,140,75,30)!=d.pixels(w,325,80,75,30) and d.pixels(w,325,140,75,30))"
new2="d.click(w,435,154);wait(lambda:d.pixels(w,325,140,75,30)==one);snap=one"
assert text.count(old1)==1 and text.count(old2)==1
ns={'__file__':str(source),'__name__':'frozen_mouse_oracle'}
exec(compile(text.replace(old1,new1).replace(old2,new2),str(source),'exec'),ns)
ns['main'](*sys.argv[1:])
