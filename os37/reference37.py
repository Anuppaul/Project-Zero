"""Host reference. Rebuild the entire screen from expected events and PZFS records."""
from lab37 import *
from oracle36 import Model,rgb,ImageDraw
from overlay37 import GLYPHS
from panels import HINTS,TITLES
names={2:'Notes',3:'Goals'}
class Model37(Model):
    def __init__(self,records):
        super().__init__()
        self.order=[]
        self.mode=1
        self.records=records
        self.cursor=0
        self.directory=1
        self.item=0
        self.textbox=''
        self.point=0
        self.history=['Session ready']
        self.unread=True
        self.upper=False
    def event(self,msg):
        self.history=[msg,*self.history[:5]]
        self.unread=True
    def listing(self):
        items=[]
        if self.mode==4:return ['    '+x for x in self.history]
        if self.mode==5:return ['RUN '+names[x] for x in sorted(self.order)]
        query=self.textbox.lower() if self.mode==3 else ''
        if self.mode in (1,3):
            for s in names.values():
                if query in s.lower():items.append('APP '+s)
        if self.mode in (2,3):
            for r in self.records[3:]:
                if not r:continue
                kind,parent,name,data=r
                if self.mode==2 and parent!=self.directory:continue
                if self.mode==3 and not any(query in x.decode().lower() for x in [name,data]):continue
                items.append(('DIR ' if kind==1 else 'TXT ')+name.decode())
        return items
    def image(self):
        im=super().image()
        draw=ImageDraw.Draw(im)
        def box(x,y,w,h,c):
            draw.rectangle((x,y,x+w-1,y+h-1),fill=rgb(c))
        ink=0xeaf4f8;mint=0x70e6c6;muted=0xabc3d9;panel=0x1b324a;dark=0xa192c;active=0x22665e
        def label(x,y,w,h,bg,s='',color=ink,scale=1):
            box(x,y,w,h,bg)
            for n,ch in enumerate(s):
                px=x+8+7*n*scale
                py=y+(h-7*scale)//2
                for v,mask in enumerate(bytes.fromhex(GLYPHS.get(ch,GLYPHS['?']))):
                    for u in range(5):
                        if mask&(16>>u):box(px+u*scale,py+v*scale,scale,scale,color)
        label(0,0,640,30,dark,'ZERO',mint)
        for x,width,s in [(58,68,'F1 Menu'),(130,74,'F9 Files'),(208,76,'F10 Find'),(288,88,'F11 Inbox'),(380,86,'Tab Tasks')]:
            mark=x==288 and self.unread
            label(x,3,width,24,active if mark else 0x254966,s+('!' if mark else ''))
        current=names[self.order[-1]] if self.order else 'No active window'
        label(471,3,165,24,panel,current.ljust(19)+f'{len(self.order):02d}',mint)
        mode=self.mode
        if not mode:return im
        box(40,56,568,392,0x7111e);box(34,50,568,392,0x426079);box(35,51,566,390,panel)
        side=0x12283f
        box(35,51,144,390,side);label(44,66,128,44,side,'DESK',mint,2)
        for k,s in enumerate(['Launcher','Files','Search','Inbox','Tasks'],1):
            selected=k==(mode if mode<6 else 2)
            label(44,116+(k-1)*39,126,34,active if selected else side,s,ink if selected else muted)
        label(44,375,125,22,side,'PROJECT ZERO',mint)
        label(44,399,125,22,side,'Native  R37',muted)
        label(194,64,384,42,panel,TITLES[mode],ink,2)
        s=self.textbox[:self.point]+'|'+self.textbox[self.point:]
        if mode==2:subtitle='Home' if self.directory==1 else self.records[self.directory-1][2].decode()
        elif mode in (9,10):subtitle=self.records[self.item-1][2].decode()
        else:subtitle={1:'Signed applications',3:s,4:'Recent activity',5:'Running windows'}.get(mode,'Name')
        if self.upper and 6<=mode<=9:subtitle=subtitle.ljust(37)+'ABC'
        label(198,111,382,29,dark,subtitle,mint)
        label(194,398,400,32,panel,HINTS[mode],muted)
        items=self.listing()
        if mode==10:items=['Delete this item permanently?']
        elif mode>=6:items=[s[i:i+40] for i in range(0,len(s),40)]
        if not items:items=['No items']
        start=max(0,self.cursor-5) if mode<6 else 0
        for i,txt in enumerate(items[start:start+6]):
            listed=mode<6 and txt!='No items'
            selected=listed and self.cursor==i+start
            if mode==1:txt=txt.ljust(24)+('English / Bengali' if 'Notes' in txt else 'Task tracker')
            label(198,151+35*i,382,31,active if selected else 0x203c55 if listed else panel,txt,mint if selected else ink)
        if self.history:label(198,369,382,24,panel,self.history[0],0xffc782)
        box(35,51,4,390,mint);box(198,360,382,1,0x32516c);box(44,333,125,1,0x32516c)
        return im
