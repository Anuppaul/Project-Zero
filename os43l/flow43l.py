"""QMP input, actual scanout and independent on-disk comparisons."""
import sys
from lab43l import *
def flow(m):
    o=Model(m)
    o.execute('format')
    with live(m) as x:
        mount(x);visible(x,o)
        screen(x,'empty')
        press(x,'g',*'9000',mode=19);commit(x,o,'grow',size=9000)
        press(x,'n',*'log',mode=13);commit(x,o,'put',b'log')
        press(x,'ret',*'zero',mode=14);commit(x,o,'put',b'log',b'zero')
        length=2097217
        press(x,'s',*str(length),mode=15)
        data=b'zero'.ljust(length,b'\0')
        commit(x,o,'put',b'log',data)
        screen(x,'large')
        assert press(x,'ret',mode=14)[3]==data[:64].hex().upper().encode()
        assert press(x,'f7',mode=14)[3]==b'00'
        press(x,'backspace','backspace','4','1',mode=14)
        data=data[:-1]+b'A'
        commit(x,o,'put',b'log',data)
        press(x,'ret')
        assert press(x,'f7',mode=14)[3]==b'A'
        screen(x,'tail')
        press(x,'f6')
        assert press(x,'pgdn',mode=14) and sizes(x)[1]==64
        assert press(x,'pgup',mode=14) and sizes(x)[1]==0
        mid=1048576
        assert press(x,'f4',*str(mid+1),'ret',mode=14) and sizes(x)[1]==mid
        press(x,'home','delete','delete','a','b')
        press(x,'f6',mode=14,note=b'Save or Esc')
        data=data[:mid]+b'\xab'+data[mid+1:]
        commit(x,o,'put',b'log',data)
        assert press(x,'ret','f4',*str(mid),'ret')[3]==data[mid:mid+64].hex().upper().encode()
        screen(x,'middle')
        press(x,'esc','c',*'copy',mode=17)
        assert commit(x,o,'put',b'copy',data)==1
        press(x,'r',*'second',mode=16);commit(x,o,'rename',b'copy',other=b'second')
        press(x,'delete',mode=18);commit(x,o,'delete',b'second')
        press(x,'k',mode=12,note=b'Verified')
        press(x,'u',mode=2)
        assert not x.u(j.MOUNT)
        press(x,'v',mode=12);visible(x,o)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret','f7',mode=14)[3]==b'A'
    o.check()
    print('PASS live workflow',o.gen)
def screen(x,name):
    x.frame(name)
    if '--record' in sys.argv:
        from PIL import Image
        Image.open(x.g.base/'screen.ppm').save(k.HERE/(name+'.png'))
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:flow(m)
