"""Second R37 path. Preserve mixed-script edits across modal input and recovery."""
from check37 import *

def check():
    mod,ps=packages()
    with profile(),tempfile.TemporaryDirectory() as state:
        assert m.nv(state,mod)==m.genesis(mod)
        disk=t.run(4,mod,ps,medium('catalog36',ps),'catalog36',{},state)
        raw=desktop_media(disk)
        nv=m.nv(state)
        with session(4,mod,raw,state,True) as (g,p,bounds):
            trial=Trial(g,p,bounds,ps,raw,True,'--artifacts' in sys.argv)
            s=trial.step;model=trial.model
            s('boot')
            s('ret',0,order=[2],event='Application launched')
            t.live(g,p,2,ps[NAMES[0]])
            root=b.row(g,p,2)[13]
            def private_control():
                address=m.arena(g,p)[68]&0xfffff000
                assert b.row(g,p,2)[13]==root and address
                return g.memory(address+0x500,1024)
            def edit(key,text,anchor=None):
                n=len(text.encode())
                model.text[2]=text
                model.position[2]=[n,n if anchor is None else anchor]
                s(key,app=True)
                rec=private_control()
                assert rec[40:40+n]==text.encode()
                assert struct.unpack_from('<3I',rec,28)==(n,*model.position[2])
            edit('f4','Hello বাংলা',0)
            model.values[2][0]=1
            edit('f2','Hello বাংলা',0)
            edit('k','ক');edit('semicolon','ক্');edit('x','ক্ষ')
            model.values[2][5]=1
            s('f7',app=True,event='Notes / captured')
            frozen=private_control()
            model.unread=False
            s('f11',4,save='activity')
            model.history.pop(0);s('ret')
            # Enter dismisses the selected event before the next frame.
            s('f10',3)
            trial.type('qqq')
            assert not model.listing()
            s('ret')
            s('f9',2);s('n',6);trial.type('tmp')
            s('f12')
            s('esc',2,check_disk=True);s('esc',0)
            assert frozen==private_control() and b.q(g,p,STATE+64)==6
            edit('backspace','')
            model.values[2][5]=0
            model.text[2]='ক্ষ';model.position[2]=[9,9]
            s('f7',app=True,event='Notes / restored',save='restored')
            assert private_control()[40:49]=='ক্ষ'.encode()
            assert b.q(g,p,STATE+64)==8 and g.disk.read_bytes()==raw
            print('PASS R37 modal isolation',len(trial.frames),'frames, 8 client keys, fault, preserved control page and restored conjunct')
        assert m.nv(state)==nv
if __name__=='__main__':check()
