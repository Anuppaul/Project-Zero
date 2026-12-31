"""Independent full-frame oracle for the two signed test clients. Never reads guest geometry."""
from PIL import Image,ImageDraw
from render import FONT

def rgb(value):return ((value>>16)&255,(value>>8)&255,value&255)
class Model:
    def __init__(self):
        self.order=[3,2]
        self.geo={2:[48,78,312,204],3:[274,183,312,204]}
        self.count={2:0,3:0}
        self.rect={
           2:[(16,15,76,6,0x93aac6),(16,34,268,14,0x30465f),(16,34,114,14,0x66dabe),
              (16,72,110,6,0x93aac6),(16,91,268,14,0x30465f),(16,91,202,14,0x689cf5),
              (16,131,268,14,0x30465f),(16,131,149,14,0xf6ba76)],
           3:[(14,146,290,2,0x516682),(18,98,24,48,0x82a9ff),(56,70,24,76,0x82a9ff),
              (94,85,24,61,0x82a9ff),(132,48,24,98,0x82a9ff),(170,63,24,83,0x82a9ff),
              (208,21,24,125,0x74d9c7),(246,40,24,106,0x82a9ff)]}
    def step(self,k):
        if k=='f12':return
        if k=='tab':
            self.order.append(self.order.pop(0))
            return
        i=self.order[-1]
        self.count[i]+=1
        if k in ('esc','d','x'):self.order.pop()
        elif k=='e':self.rect[i][7]=None
        elif k=='c':self.rect[i][7]=(292,160,640,480,0xcf89fe)
        elif k in ('a','b'):self.rect[i][2]=(16,34,176,14,0xffbb78) if i==2 else (56,35,24,111,0xefa873)
        else:
            index,dx={'right':(0,16),'left':(0,-16),'up':(1,-16),'down':(1,16),'equal':(2,16),'minus':(2,-16)}[k]
            next_geo=self.geo[i].copy();next_geo[index]+=dx
            x,y,w,h=next_geo
            if 0<=x<=634-w and 34<=y<=474-h and w>=144:self.geo[i]=next_geo
    def image(self):
        im=Image.new('RGB',(640,480),rgb(0x102138))
        pen=ImageDraw.Draw(im)
        def box(x,y,w,h,c):
            if w>0 and h>0:pen.rectangle((x,y,x+w-1,y+h-1),fill=rgb(c))
        def text(x,y,s):
            for i,ch in enumerate(s):
                if ch==' ':continue
                for v,row in enumerate(bytes.fromhex(FONT[ord(ch)-65])):
                    for u in range(5):
                        if row&(16>>u):pen.point((x+7*i+u,y+v),fill=rgb(0xeaf3f7))
        box(0,0,640,29,0x192f47);box(0,29,640,1,0x305069)
        box(14,9,12,12,0x62dbc0);box(17,12,6,6,0x192f47)
        text(34,11,'PROJECT ZERO');text(514,11,'NATIVE DESK')
        for i in self.order:
            x,y,w,h=self.geo[i]
            box(x+6,y+6,w,h,0x091524);box(x,y,w,h,0x526981)
            box(x+1,y+1,w-2,26,0x305966 if i==self.order[-1] else 0x4e3944)
            box(x+9,y+10,7,7,0x70dfc3)
            text(x+24,y+10,'ACTIVITY' if i==2 else 'PERFORMANCE')
            box(x+1,y+27,w-2,h-28,0x1c3046 if i==2 else 0x202d49)
            for patch in self.rect[i]:
                if patch:
                    u,v,a,b,c=patch
                    box(x+4+u,y+28+v,min(w-8-u,a),min(h-32-v,b),c)
        return im
