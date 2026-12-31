"""Independent host oracle. HarfBuzz shaping, reference UAX14, scalar RGB blend."""
import sys,struct,functools
from pathlib import Path
from unittest.mock import patch
from PIL import Image,ImageDraw
from records import ROOT,DATA
from paint36 import FONT
with patch.object(sys,'path',[str(ROOT/'r30cp'),str(ROOT/'r30w'),*sys.path]),patch.dict(sys.modules):
    sys.modules.pop('build',None)
    from mixed_oracle import Mixed
    from layout_oracle import oracle as layout
mixed=Mixed()
mixed.cp.add(0x2022)
mixed.namespace[526]=955
# Committed-only specialization of the R30-T projection.
def project(text,c,a):
    rows=[];offset=0
    lo,hi=sorted((c,a))
    for i,part in enumerate(text.split('\n')):
        if i:
            rows.append((0xffffffff,0,0,0,offset,offset+1))
            offset+=1
        rows.extend((*g[:4],offset+g[4],offset+g[5]) for g in mixed.records(part))
        offset+=len(part.encode())
    return struct.pack('<8I',offset,c,a,0xffffffff,0xffffffff,len(rows),0,0)+b''.join(
        struct.pack('<IiiiIIII',*r,2 if lo<hi and r[4]<hi and r[5]>lo else 0,0) for r in rows)

# Pixel reference from r30v/test_viewport.py, independent of the guest raster.
def scale(n):return ((abs(n)*32+500)//1000)*(-1 if n<0 else 1)
def oracle(mask,view,layout,d,scroll,cl,cx):
    w,h,x,base,ink,bg,sel,und,caret,opacity,pitch,_=d[:12]
    n,gcount,lcount,*_=struct.unpack_from('<8I',layout)
    lines=[struct.unpack_from('<8I',layout,32+i*32) for i in range(lcount)]
    groups=[struct.unpack_from('<8I',layout,32+32*lcount+i*32) for i in range(gcount)]
    rows=list(struct.iter_unpack('<IiiiIIII',view[32:]))
    dst=[bg]*(w*h)
    def rect(x0,x1,y0,y1,color):
        assert 0<=x0<=x1<=w and 0<=y0<=y1<=h
        for y in range(y0,y1):dst[y*w+x0:y*w+x1]=[color]*(x1-x0)
    drawn=0
    for line in lines[scroll:]:
        b=base+drawn*pitch
        if b+8>h:break
        fg,ng,fr,nr,*_=line
        for group in groups[fg:fg+ng]:
            *_,gx0,gx1,flags=group
            if flags&2:rect(x+gx0,x+gx1,b-32,b+8,sel)
            elif flags&1:rect(x+gx0,x+gx1,b+4,b+6,und)
        pen=0
        for gid,adv,dx,dy,lo,hi,flags,res in rows[fr:fr+nr]:
            if gid==0xffffffff:continue
            off,gw,gh,bx,by,size=struct.unpack_from('<IHHhhI',mask,16+16*gid)
            assert off and off+size<=len(mask)
            xx=x+scale(pen+dx)+bx;yy=b-scale(dy)+by
            if not (0<=xx<=w-gw and 0<=yy<=h-gh):return None
            for j,v in enumerate(mask[off:off+size]):
                row,col=divmod(j,gw);k=(yy+row)*w+xx+col
                alpha=((v+(v>>7))*opacity)>>8
                dst[k]=sum((((dst[k]>>bit&255)*(256-alpha)+(ink>>bit&255)*alpha)>>8)<<bit for bit in (0,8,16,24))
            pen+=adv
        drawn+=1
    if scroll<=cl<scroll+drawn:
        b=base+(cl-scroll)*pitch;rect(x+cx,x+cx+2,b-32,b+8,caret)
    return struct.pack('<%dI'%len(dst),*dst),drawn

@functools.lru_cache(maxsize=256)
def text_image(text,c,a,w,h,caret):
    view=project(text,c,a)
    table=layout(view,w-26,text.encode())
    cl,cx=struct.unpack_from('<II',table,12)
    scroll=max(0,cl+1-h//48)
    d=(w,h,12,40,0xf1f5ff,0x132539,0x336591,0x66dfc5,caret,256,48,0)
    raw=oracle(DATA[299],view,table,d,scroll,cl,cx)[0]
    return Image.frombytes('RGB',(w,h),raw,'raw','BGRX')

from controls import DIGITS
def rgb(c):return (c>>16,c>>8&255,c&255)
class Model:
    def __init__(self):
        self.order=[3,2]
        self.text={2:'Hello বাংলা',3:'কর্ম তালিকা'}
        self.position={i:[len(s.encode())]*2 for i,s in self.text.items()}
        self.values={2:[0,1,0,0,80,0],3:[0,1,0,0,60,0]}
        self.calls={2:0,3:0}
    def image(self):
        im=Image.new('RGB',(640,480),rgb(0x102138))
        pen=ImageDraw.Draw(im)
        def box(x,y,w,h,c):
            if w>0 and h>0:pen.rectangle((x,y,x+w-1,y+h-1),fill=rgb(c))
        def tiny(x,y,s,color=0xeaf3f7):
            for i,ch in enumerate(s):
                if ch==' ':continue
                glyph=DIGITS[int(ch)] if ch.isdigit() else FONT[ord(ch)-65]
                for v,row in enumerate(bytes.fromhex(glyph)):
                    for u in range(5):
                        if row&(16>>u):pen.point((x+7*i+u,y+v),fill=rgb(color))
        box(0,0,640,29,0x192f47);box(0,29,640,1,0x305069)
        box(14,9,12,12,0x62dbc0);box(17,12,6,6,0x192f47)
        tiny(34,11,'PROJECT ZERO');tiny(514,11,'NATIVE DESK')
        for i in self.order:
            active=i==self.order[-1]
            x=12 if i==2 else 324
            accent=0x6bdfc4 if i==2 else 0xf8bb7c
            box(x+6,54,300,410,0x091524);box(x,48,300,410,0x526981)
            box(x+1,49,298,26,0x305966 if active else 0x4e3944)
            box(x+9,58,7,7,0x70dfc3)
            tiny(x+24,58,'NOTES' if i==2 else 'GOALS')
            box(x+1,75,298,382,0x1c3046 if i==2 else 0x202d49)
            x+=14
            def caption(s,y):
                n=len(s.encode())
                im.paste(text_image(s,n,n,272,60,0x132539),(x,y))
            dark=0x203046
            if i==2:caption('Notebook',84)
            else:
                box(x,84,272,60,dark)
                for j,value in enumerate([20,50,30,75,92,65,55,80]):
                    h=60*value//100
                    box(x+j*34,144-h,33,h,accent)
            s=self.text[i];cur,anchor=self.position[i]
            if s=='া':s='?';cur=anchor=1
            im.paste(text_image(s,cur,anchor,272,104,accent if active else 0x132539),(x,154))
            locale,toggle,layer,progress,target,action=self.values[i]
            for off,w,hint in [(0,34,'F2'),(44,34,'F6'),(88,34,'F3'),(136,136,'MOVE')]:
                box(x+off,272,w,46,dark)
                tiny(x+off+(w-28)//2,308,hint,0x9db3c4)
            for off,value in [(0,locale),(44,toggle)]:
                box(x+off,272,34,30,0x567390)
                box(x+off+2,274,30,26,0x101e2d)
                if value:box(x+off+3,275,28,24,accent)
            face=accent if layer else 0x405069
            box(x+90,272,30,30,face);box(x+88,274,34,26,face)
            box(x+102,286,6,2,0x112036)
            if layer:box(x+104,284,2,6,0x112036)
            box(x+136,285,136,4,0x406285)
            box(x+136+128*target//100,272,8,30,accent)
            caption((('Capture','Restore') if i==2 else ('Done','Undo'))[action],332)
            if action:box(x,389,272,3,accent)
            tiny(x+236,359,'F7',0x9db3c4)
            box(x,406,272,32,dark);box(x,406,272*progress//100,16,accent)
            tiny(x+122,428,'F5',0x9db3c4)
        return im
