"""Actual USB input, denial paths, pagination, row reuse and legacy data checks."""
from lab43n import *
def click(x,left,top,mode=14):
    def send(kind,**data):x.g.qmp('input-send-event',events=[dict(type=kind,data=data)])
    x.start()
    for k,axis,target in [(0,'x',left),(4,'y',top)]:
        delta=target-x.u(j.board.D+0x64+k)
        while delta:
            step=max(-110,min(110,delta))
            send('rel',axis=axis,value=step);delta-=step
        x.wait(lambda:x.u(j.board.D+0x64+k)==target,'move '+axis)
    old=x.u(U+192)
    for down in (True,False):
        send('btn',button='left',down=down)
        if down:time.sleep(.08)
    x.wait(lambda:x.u(U+192)>old and ui(x)[0]==mode,'open')
    x.frame('pointer')
    print('POINTER',left,top,ui(x)[:2],flush=True)
    x.start()

def edges(m):
    o=Model(m)
    o.execute('format')
    o.execute('put',b'full',bytes(65536))
    with live(m) as x:
        mount(x)
        def no(keys,mode,note):
            result=press(x,*keys,mode=mode,note=note)
            assert x.u(j.MOUNT) and x.g.memory(x.p+j.ROOT,32)==o.nv
            assert not any(lab.counters(x.g,d)[0] for d in ('release','replica'))
            print('REFUSED',mode,note.decode())
            return result[3]
        no(['n','ret'],13,b'Invalid name')
        no(['esc','n','slash','ret'],13,b'Invalid name')
        no(['esc','n',*'full','ret'],13,b'Name already')
        no(['esc','c','a','ret'],17,b'No free')
        no(['esc','n','a','ret'],13,b'No free')
        no(['esc','g',*'15','ret'],19,b'Invalid name')
        no(['esc','g',*str(o.max+1),'ret'],19,b'Invalid name')
        no(['esc','s','x','ret'],15,b'Invalid value')
        no(['esc','ret','f4',*'65537','ret'],20,b'Invalid value')
        assert no(['esc','ret','backspace','ret'],14,b'Invalid value')==b'0'*127
        assert no(['z','ret'],14,b'Invalid value')==b'0'*127+b'z'
        assert no(['backspace','1','ret'],14,b'No free')==b'0'*127+b'1'
        press(x,'esc','delete','esc',mode=12);visible(x,o)
        press(x,'delete');commit(x,o,'delete',b'full')
        click(x,64,130,13);press(x,'esc',mode=12)
        for key in 'abcdefg':
            press(x,'n',key);commit(x,o,'put',key.encode())
        assert visible(x,o)==6
        click(x,230,166)
        assert x.g.memory(x.p+U+0xf20,64)==b'b'.ljust(64,b'\0')
        press(x,'esc','delete');commit(x,o,'delete',b'b')
        press(x,'n','x');assert commit(x,o,'put',b'x')==1
        press(x,'up');assert visible(x,o)==0
        press(x,'down');assert visible(x,o)==1
        name='x'*63
        press(x,'r',*name,'y',mode=16,note=b'Text limit')
        commit(x,o,'rename',b'x',other=name.encode())
        press(x,'delete',mode=18)
        x.frame('confirm')
        panel=x.g.memory(x.p+j.abi.w.SIDE,2048)
        assert b''.join(panel[64*k+16:64*k+48] for k in (26,27))==name.encode()+b'\0'
        press(x,'esc','u',mode=2)
        assert not any(x.g.memory(x.p+j.M,SLOT)) and not any(x.g.memory(x.p+U+0xe20,480))
        assert not x.u(j.MOUNT)
        assert x.g.disk.read_bytes()==m.raw
    o.check()
    o.execute('list')
    print('PASS invalid inputs, draft retention, no-space, pointer scrolling, row reuse, unchanged work disk')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),135169) as m:edges(m)
