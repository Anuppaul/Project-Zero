"""Background copy that inserts ahead of a different editor's selection."""
from lab43m import *
def test(m):
    o=Model(m);o.execute('format')
    size=(48<<20)+3
    with live(m) as x:
        mount(x)
        press(x,'g',*str(o.max));commit(x,o,'grow',size=o.max)
        for name,value in [('temp',''),('source','red'),('target','blue')]:
            press(x,'n',*name);commit(x,o,'put',name.encode())
            if value:
                press(x,'ret',*value);commit(x,o,'put',name.encode(),value.encode())
        content=b'red'.ljust(size,b'\0')
        press(x,'up','s',*str(size));commit(x,o,'put',b'source',content)
        press(x,'up','delete');commit(x,o,'delete',b'temp')
        assert visible(x,o)==0
        press(x,'b','z','ret',mode=12,note=b'Background started')
        assert x.u(k.STATUS+k.STRAND)==2
        press(x,'down','c','z','ret',mode=17,note=b'Name already')
        assert x.u(k.STATUS+k.STRAND)==2
        assert press(x,'esc','ret','x',mode=14)[3]==b'bluex'
        assert x.u(k.STATUS+k.STRAND)==2 and ui(x)[1][1]==1
        print('EDITING',*ui(x)[1][:2],x.u(k.PROGRESS+k.STRAND))
        x.wait(lambda:not x.u(U+0xbf0) and ui(x)[2].startswith(b'Background operation saved'),'copied',180)
        o.change('put',b'z',content)
        assert x.g.memory(x.p+j.M,SLOT)==o.meta and x.g.memory(x.p+j.ROOT,32)==o.nv
        assert o.a==m.disk.read_bytes() and o.b==(m.path/'replica.img').read_bytes()
        print('DISKS',o.gen,sha(o.a),sha(o.b),o.nv.hex())
        assert ui(x)[0]==14 and ui(x)[3]==b'bluex'
        assert commit(x,o,'put',b'target',b'bluex')==2
        print('REBOUND',o.gen,2,'bluex')
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret')[3][:6]==b'726564'
        assert sizes(x)==(size,0)
        assert press(x,'esc','down','down','ret')[3]==b'bluex'
    o.check()
    print('PASS reserved name refusal, concurrent copy and read, draft retention, row rebinding and cold copies')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),327681) as m:test(m)
