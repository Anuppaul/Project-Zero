"""Exercise real consecutive CPL3 faults, fail-closed display and manual rearm."""
import check_ui as ui
from lab import *
def burst(g,p,bounds,mod,ps,n,fault,artifacts,ending):
    def settled():
        return not b.q(g,p,STATE) and not b.q(g,p,LIVE+24) and not b.q(g,p,STATE+80)
    def key(k,completed):
        before=b.q(g,p,0x199000+168)
        g.qmp('cont')
        for down in (True,False):
            g.qmp('input-send-event',events=[{'type':'key','data':{'down':down,'key':{'type':'qcode','data':k}}}])
            time.sleep(.045)
        ui.ready(g,p,bounds,lambda:b.q(g,p,0x199000+168)>=before+2 and completed())
    ui.ready(g,p,bounds,lambda:all(m.hb(g,p,i)>6 for i in (2,3,4)) and settled())
    ui.service_maps(g,p,fault)
    model=ui.Model()
    original=ui.screens(g,p,model,'initial',False)
    roots=[b.row(g,p,i)[13] for i in (2,3,4)]
    key('f12',lambda:b.q(g,p,0x374000)==5)
    assert t.qwords(g,p+STATE+32,3)==(2,3,6) and b.q(g,p,STATE+112)==3
    assert not any(g.memory(p+BACK,1228800))
    g.qmp('screendump',filename='dark.ppm')
    with ui.Image.open(g.base/'dark.ppm') as im:assert not any(im.convert('RGB').tobytes())
    hearts=[m.hb(g,p,i) for i in (2,3,4)]
    key('a',lambda:all(m.hb(g,p,i)>hearts[i-2]+8 for i in (2,3,4)))
    assert b.q(g,p,0x374000)==5 and b.q(g,p,STATE+40)==3
    assert b.q(g,p,STATE+64)==b.q(g,p,STATE+80)==0
    print('PASS three #UD faults, two automatic restarts, parked state 5, blank scanout, no hidden key delivery, surviving apps advanced')
    key('f12',lambda:b.q(g,p,STATE+32)==3 and b.hb(g,p,0)>4 and settled())
    assert b.q(g,p,STATE+112)==0 and b.q(g,p,STATE+40)==3
    assert [b.row(g,p,i)[13] for i in (2,3,4)]==roots
    assert ui.screens(g,p,model,'rearmed',False)==original
    print('PASS rearmed by F12, identical scanout',original)
if __name__=='__main__':
    with patch.object(ui,'check',burst):ui.run(4,'burst')
