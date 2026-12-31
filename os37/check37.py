"""Actual shell workflow. QMP reads RAM, captures VGA and sends key make/break pairs."""
from lab37 import *
from reference37 import Model37
from regress import old
from registry_abi import cap
import statistics

def manager_maps(g,p):
    root=p+0x37c000
    assert b.q(g,p,w.C+88)==2 and b.q(g,p,w.C+120)==3
    assert t.qwords(g,p+cap(16),5)==(1,16,1,4144,1)
    code=w.shell37.body(f.k.Bytes)
    with patch.object(b,'SIZE',END):_,_,_,sections=b.pe()
    vs,va,rs,fo,_=sections['.text']
    addr=p-sections['.data'][1]+va+v.c.EFI.index(code)-fo
    assert addr%4096==0 and g.memory(addr,len(code))==code
    nx=1<<63
    wanted={0:b.q(g,p,0x123000)&~32,8:root+4096+7,4096:root+8192+7,8192:root+12288+7,
            12288:root+24576+5,12296:root+16384+nx+7,12312:root+20480+nx+7}
    for i in range((len(code)+4095)//4096):wanted[12320+8*i]=addr+i*4096+5
    assert {8*i:q&~(96 if i>=1536 else 32) for i,q in enumerate(t.qwords(g,root,2048)) if q}==wanted
    print('PASS manager page tables, read-only code and restricted capability',len(code),t.sha(code))

class Trial:
    def __init__(self,g,p,bounds,ps,raw,fault,save):
        self.g,self.p,self.bounds,self.ps,self.raw,self.fault,self.save=g,p,bounds,ps,raw,fault,save
        self.frames=[];self.ms=[]
        self.records=[(1,0,b'',b''),*m.b.r.a.files(w.boot(w.MODE),(0,1)),(1,1,b'Documents',b''),
                      (2,4,b'welcome',WELCOME),(2,1,b'agenda',b'focus'),None,None]
        self.gen=9
        self.model=Model37(self.records)
    def commit(self,i,value):
        self.records[i-1]=value
        self.gen+=1
        slot=(self.gen-1)%2
        body=fixture.encode_body(self.gen,self.records)
        at=(16+16*slot)*512
        self.raw=self.raw[:at]+fixture.encode_commit(self.gen,slot,body)+body+self.raw[at+3072:]
    def step(self,k,mode=None,*,cursor=None,entry=None,point=None,folder=None,item=None,event=None,order=None,save=None,app=False,check_disk=False):
        g,p,model=self.g,self.p,self.model
        if mode is not None:
            model.mode=mode
            model.cursor=0
            model.textbox='';model.point=0;model.upper=False
        if cursor is not None:model.cursor=cursor
        if folder is not None:model.directory=folder
        if item is not None:model.item=item
        if entry is not None:model.textbox=entry;model.point=len(entry)
        if point is not None:model.point=point
        if event:model.event(event)
        if order is not None:model.order=order
        before=t.qwords(g,p+STATE,12)
        keys=b.q(g,p,M+0xc0)
        seen=b.q(g,p,0x199000+168)
        start=time.monotonic()
        if k!='boot':
            g.qmp('cont')
            for down in (True,False):
                g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}])
                if down:time.sleep(.045)
        def ready():
            if b.row(g,p,1)[6]:raise AssertionError(('manager fault',b.row(g,p,1)[:12]))
            if not b.q(g,p,M+72) or not b.q(g,p,STATE+8):return False
            if k!='boot':
                if b.q(g,p,0x199000+168)<seen+2 or b.q(g,p,STATE+8)<=before[1]:return False
                if k=='f12':
                    if b.q(g,p,STATE+32)<=before[4]:return False
                elif app:
                    if b.q(g,p,STATE+64)<=before[8]:return False
                elif b.q(g,p,M+0xc0)<=keys:return False
            return not any((b.q(g,p,STATE),b.q(g,p,LIVE+24),b.q(g,p,w.Q),b.q(g,p,w.Q+128),b.q(g,p,M+0x98)&0xffffffff))
        old.ready(g,p,self.bounds,ready)
        # Wait for the manager and clients to observe the publication. A
        # launch spans several syscalls before the client mounts its controls.
        ticks=b.q(g,p,M+64)
        g.qmp('cont')
        old.ready(g,p,self.bounds,lambda:ready() and b.q(g,p,M+64)>=ticks+3 and all(m.hb(g,p,i)>=6 for i in model.order))
        elapsed=(time.monotonic()-start)*1000
        data=g.memory(p+M,4096)
        self.data=data
        counts=struct.unpack_from('<14I',data,128)
        actual=[data[768+32*i:800+32*i].rstrip(b'\0').decode() for i in range(counts[10])]
        print('input',k,counts[:5],actual[:1],flush=True)
        assert counts[0]==model.mode and counts[2]==model.directory and counts[3]==len(model.listing()),(counts,model.listing())
        if 1<=model.mode<=5:assert counts[1]==model.cursor
        assert actual==model.history and bool(counts[11])==model.unread
        assert counts[13]==int(model.upper)
        assert data[256:256+counts[4]]==model.textbox.encode() and counts[12]==model.point
        assert b.q(g,p,w.Q+8)==int(bool(model.mode)) and b.q(g,p,w.Q+16)==b.q(g,p,w.Q+24)==b.q(g,p,M+0xc0)
        assert b.q(g,p,STATE+72)==0
        assert b.q(g,p,LIVE)==(len(model.order)<<32)+(model.order[-1] if model.order else 0)
        assert g.memory(p+LIVE+32,14)==bytes(model.order).ljust(14,b'\0')
        assert g.memory(p+SIDE,16384)==g.memory(p+FROZEN,16384)
        if k=='boot' or k=='f12':manager_maps(g,p)
        if k=='f12':assert b.q(g,p,STATE+40)==int(self.fault)
        if check_disk or k=='boot':
            assert g.disk.read_bytes()==self.raw
            assert g.memory(p+0x19d000,2560)==fixture.encode_body(self.gen,self.records)
            print('PZFS',self.gen,t.sha(self.raw))
        try:digest=old.screens(g,p,model,k,False)
        except AssertionError:
            model.image().save('/tmp/wanted37.png')
            Image.open(g.base/'frame.ppm').save('/tmp/got37.png')
            raise
        if save and self.save:
            with Image.open(g.base/'frame.ppm') as im:im.save(H/(save+'.png'))
        self.frames.append(digest)
        if k!='boot':self.ms.append(elapsed)
        print('VGA',len(self.frames),k,'mode',model.mode,'ms',round(elapsed,2),digest,flush=True)
    def type(self,s):
        for ch in s:self.step(ch,entry=self.model.textbox+ch)
    def workflow(self):
        s=self.step;model=self.model;g=self.g;p=self.p
        s('boot',save='launcher')
        s('ret',0,order=[2],event='Application launched')
        t.live(g,p,2,self.ps[NAMES[0]])
        model.text[2]+='a';model.position[2]=[22,22]
        s('a',app=True)
        model.values[2][5]=1
        s('f7',app=True,event='Notes / captured')
        s('f10',3);self.type('go')
        s('ret',0,order=[2,3],event='Application launched')
        t.live(g,p,3,self.ps[NAMES[1]])
        model.values[3][5]=1;model.values[3][4]=100
        s('f7',app=True,event='Goals / done',save='desktop')
        s('tab',5,save='tasks')
        s('ret',0,order=[3,2],event='Window activated')
        s('f1',1);s('down',cursor=1);s('ret',0,order=[2,3],event='Window activated')
        s('f9',2,folder=1)
        s('delete',10,item=4);s('ret',event='Folder is not empty',check_disk=True)
        s('esc',2);s('ret',2,folder=4)
        s('ret',9,item=5,entry=WELCOME.decode(),save='capacity')
        s('x',event='Text limit reached')
        s('home',point=0);s('right',point=1)
        s('backspace',entry=WELCOME.decode()[1:],point=0)
        model.upper=True
        s('f3');s('1',entry='!'+WELCOME.decode()[1:],point=1);s('end',point=192)
        s('esc',2,check_disk=True)
        s('d',7);s('ret',event='Invalid name or request',check_disk=True);self.type('lab')
        self.commit(7,(1,4,b'lab',b''))
        s('ret',2,event='Folder created',check_disk=True)
        s('down',cursor=1);s('ret',2,folder=7)
        s('n',6);self.type('log')
        self.commit(8,(2,7,b'log',b''))
        s('ret',2,event='File created',check_disk=True)
        s('ret',9,item=8)
        self.type('zen')
        s('left',point=2);s('r',entry='zern',point=3);s('delete',entry='zer');s('o',entry='zero')
        self.commit(8,(2,7,b'log',b'zero'))
        s('ret',2,event='File saved',check_disk=True)
        s('n',6);self.type('log');s('ret',event='Name already exists',check_disk=True)
        s('backspace',entry='lo');s('ret',event='No available record',check_disk=True);s('esc',2)
        s('r',8,item=8,entry='log');s('s',entry='logs')
        self.commit(8,(2,7,b'logs',b'zero'))
        s('ret',2,event='Item renamed',save='files',check_disk=True)
        s('backspace',2,folder=4);s('backspace',2,folder=1)
        s('f10',3)
        for i in range(1,7):s('down',cursor=i)
        s('down',cursor=6);s('up',cursor=5)
        s('z',entry='z',cursor=0);s('e',entry='ze',save='search')
        s('ret',9,folder=7,item=8,entry='zero')
        s('f12',save='recovered')
        s('esc',2)
        s('delete',10,item=8);s('esc',2,check_disk=True)
        s('f9',2,folder=1);s('down',cursor=1);s('delete',10,item=6)
        self.commit(6,None)
        s('ret',2,event='Item deleted',check_disk=True)
        model.unread=False
        s('f11',4,save='inbox');s('down',cursor=1)
        model.history.pop(1);s('ret')
        model.history=[];s('delete',cursor=0)
        s('tab',5)
        s('delete',order=[3],event='Window closed')
        assert not any(m.arena(g,p)[64:95]) and b.cap(g,p,2)[4]==0
        s('f1',1);model.text[2]='Hello বাংলা';model.position[2]=[21,21];model.values[2][5]=0
        s('ret',0,order=[3,2],event='Application launched')
        assert b.row(g,p,2)[0]==2
        t.live(g,p,2,self.ps[NAMES[0]])
        s('esc',app=True,order=[3],event='Window closed')
        s('esc',1,app=True,order=[],event='Window closed')
        assert b.q(g,p,STATE+64)==5
        print('PASS shell workflow',len(self.frames),'frames, median input-to-observation ms',round(statistics.median(self.ms),2))
    def cold(self,first):
        self.records[:]=first.records
        self.gen=first.gen
        self.step('boot')
        self.step('f10',3);self.type('logs')
        self.step('ret',9,folder=7,item=8,entry='zero',check_disk=True,save='reboot')
        print('PASS cold reboot disk',t.sha(self.raw),'generation',self.gen,len(self.frames),'frames')
def run(n,fault=False,save=False):
    mod,ps=packages()
    with profile(),tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        installed=t.run(n,mod,ps,medium('catalog36',ps),'catalog36',{},state)
        raw=desktop_media(installed)
        initial_nv=m.nv(state)
        generation,catalog=m.snapshot(installed)
        assert generation==4 and initial_nv==m.sha(catalog[16:48]+m.sha(catalog))
        with session(n,mod,raw,state,fault) as (g,p,bounds):
            first=Trial(g,p,bounds,ps,raw,fault,save);first.workflow()
            assert g.memory(p+0x388000,5120)==catalog
            disk=g.disk.read_bytes()
            assert disk==first.raw and m.snapshot(disk)==m.snapshot(installed)
        assert m.nv(state)==initial_nv
        with session(n,mod,disk,state,False) as (g,p,bounds):
            second=Trial(g,p,bounds,ps,disk,False,save);second.cold(first)
            assert g.memory(p+0x388000,5120)==catalog
            assert g.disk.read_bytes()==disk
        assert m.nv(state)==initial_nv
        print('PASS session37',n,'fault',fault,'unchanged catalog and TPM, total frames',len(first.frames)+len(second.frames))
if __name__=='__main__':run(int(sys.argv[1]),'--fault' in sys.argv,'--artifacts' in sys.argv)
