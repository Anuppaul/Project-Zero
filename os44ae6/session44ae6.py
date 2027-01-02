"""Host controls for a real Secure Boot guest. No writes to guest memory."""
from pathlib import Path
import time,struct
from lab44ae6 import (rig,machine,install,launch,catalog,lab,close,frame,page_state,audit,v)
from fixture44 import river
from core44c import LIVE, STATE, files
from board import D


class Session:
    def __init__(self,x,pa,out=None):
        self.x,self.pa,self.out=x,pa,out
    def fields(self,off,fmt):
        f=struct.Struct('<'+fmt)
        return f.unpack(self.x.g.memory(self.pa[4]+off,f.size))
    def web(self):
        return self.fields(0x500,'16I')
    def disk(self):
        return self.fields(0x490,'9I')
    def capture(self,name,save=True):
        path=self.out/(name+'.png') if self.out and save else None
        digest=frame(self.x,name,path)[0]
        print('VIEW',name,*self.web(),flush=True)
        return digest
    def key(self,key,paint=True):
        before=self.fields(0x218,'I')[0]
        self.x.key(key,True)
        if paint:self.x.wait(lambda:self.fields(0x218,'I')[0]>before,'browser draw '+key,320)
        return self.web()
    def send(self,kind,**args):
        self.x.g.qmp('input-send-event',events=[{'type':kind,'data':args}])
    def move(self,x,y):
        hw=self.x
        hw.start()
        assert hw.u(D+0x40)
        for axis,end,offset in [('x',x,D+0x64),('y',y,D+0x68)]:
            current=hw.u(offset)
            while end!=current:
                step=min(max(end-current,-100),100)
                self.send('rel',axis=axis,value=step)
                current+=step
                hw.wait(lambda:hw.u(offset)==current,'mouse '+axis,10)
        assert (hw.u(LIVE+64),hw.u(LIVE+68))==(x,y)
    def button(self,name):
        for down in (True,False):
            self.send('btn',button=name,down=down)
            time.sleep(.08)
    def click(self,cx,cy,paint=True,button='left'):
        hw=self.x
        ox,oy=struct.unpack('<II',hw.g.memory(hw.p+LIVE+512+8,8))
        self.move(ox+cx,oy+cy)
        before=self.fields(0x218,'I')[0]
        self.button(button)
        if paint:hw.wait(lambda:self.fields(0x218,'I')[0]>before,'click '+str((cx,cy,button)),90)
        return self.web()
