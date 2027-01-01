"""Physical-style USB mouse input through QMP. All positions are window-relative."""
from session44c import D,LIVE,rig,audit,struct
from core44c import BIG,SMALL


def mouse(b):
    x=b.x
    def geometry():
        return struct.unpack('<4I',x.g.memory(x.p+LIVE+520,16))
    def click(x,y,paint=True):
        print('CLICK',x,y,flush=True)
        return b.click(x,y,paint)
    def wheel(name,top):
        before=b.web()[6]
        b.button(name)
        x.wait(lambda:b.web()[6]==top,name,10)
        print('WHEEL',name,before,top)
    assert geometry()==BIG
    assert click(180,350)[2]==2
    assert click(18,47)[2]==1
    assert click(45,47)[2]==2
    assert click(68,47)[2]==2
    assert click(95,47)[2]==1
    print('PASS clickable text link and all four navigation buttons')
    wheel('wheel-down',1)
    wheel('wheel-up',0)
    assert click(622,383)[6]==6
    assert click(622,72)[6]==0
    assert click(156,265)[2]==1 and b.fields(0x588,'I')[0]==7
    b.capture('selection')
    assert click(197,16)[:3]==(1,2,3)
    assert click(62,16)[:3]==(0,2,1)
    assert click(290,16)[:3]==(0,1,1)
    assert click(609,47)[4]==1
    assert click(486,78)[:3]==(1,2,3)
    assert click(290,16)[:3]==(0,1,1)
    print('PASS scrollbar track, row selection, new tab, switch, both close paths and menu')
    assert click(210,46)[4]==2
    for k in 'guide':b.key(k)
    assert click(540,48)[2]==3
    click(584,16)
    assert geometry()==SMALL
    b.capture('compact')
    click(508,16)
    assert geometry()==BIG
    click(554,16,False)
    x.wait(lambda:rig.ui(x)[0]!=0 and x.u(LIVE+512+244)==1,'minimize',15)
    b.capture('tasks',False)
    x.key('ret')
    x.wait(lambda:rig.ui(x)[0]==0 and not x.u(LIVE+512+244),'restore',15)
    b.capture('returned',False)
    print('PASS address action, compact, maximize, minimize to Tasks and restore')
    click(581,47,False)
    x.wait(lambda:rig.ui(x)[0]==2,'folder')
    x.key('tab');x.key('ret')
    x.wait(lambda:not rig.ui(x)[0],'return from Files')
    assert x.u(D+0x5c)>=15
    click(607,16,False)
    x.wait(lambda:not x.u(audit.pool(2)) and not x.u(LIVE+512),'mouse close')
    assert not any(audit.m.arena(x.g,x.p)[64:96]) and audit.b.cap(x.g,x.p,2)[4]==0
    print('PASS folder action, window close and task reclamation, USB pointer reports',x.u(D+0x58),'clicks',x.u(D+0x5c))
