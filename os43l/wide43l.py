"""Write, copy, truncate and remount real sparse files via the native Files panel."""
from lab43l import *
from oracle43l import overlay

FOUR=1<<32
MAX=(1<<64)-1
def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    prefix=b'hello'.ljust(4096,b'\0')
    blocks={}
    def raw():return overlay(prefix,blocks)
    def change(pos,value):
        base=4096+(pos-4096)//4032*4032
        page=blocks.setdefault(base,bytearray(4032))
        page[pos-base:pos-base+len(value)]=value
    with live(m) as x:
        mount(x)
        def put(size,buf,pages=1,row=0):
            press(x,'ret',mode=12)
            assert sizes(x)[0]==size
            scratch=max(len(buf)//4096,a.records.get(row,(0,0,0))[2]) if pages else len(buf)//4096
            area=a.put(row,b'test' if not row else b'copy',size,buf,pages,area=a.plan(scratch))
            print('FILE64',a.gen,row,size,area,len(buf)//4096,sha(buf),flush=True)
            a.disks(x)
        press(x,'n',*'test');put(0,bytes(4096),0)
        press(x,'ret',*'hello');put(5,prefix,0)
        press(x,'s',*str(MAX+1),'ret',mode=15,note=b'Invalid value')
        press(x,'esc','s',*str(FOUR+7));put(FOUR+7,raw())
        assert press(x,'ret','f7',mode=14)[3]==b'00'*7
        assert sizes(x)==(FOUR+7,FOUR)
        press(x,'backspace','backspace','a','5')
        change(FOUR+6,b'\xa5');put(FOUR+7,raw())
        press(x,'s',*str(MAX));put(MAX,raw())
        screen(x,'wide')
        assert press(x,'ret','f7')[3]==b'00'*63
        assert sizes(x)==(MAX,MAX-63)
        press(x,'a','a','ret',mode=14,note=b'File length overflow')
        assert not x.u(k.STATUS) and x.g.memory(x.p+k.ROOT,32)==a.nv
        press(x,'backspace','backspace','backspace','backspace','f','e')
        change(MAX-1,b'\xfe');put(MAX,raw())
        assert press(x,'ret','f7')[3]==b'00'*62+b'FE'
        assert sizes(x)==(MAX,MAX-63)
        screen(x,'max')
        press(x,'pgdn')
        assert sizes(x)==(MAX,MAX-63)
        pos=(1<<56)+8192
        assert press(x,'f4',*str(pos+1),'ret')[3]==b'00'*64
        assert sizes(x)==(MAX,pos)
        press(x,'home','delete','delete','5','a')
        change(pos,b'Z');put(MAX,raw())
        assert press(x,'ret','f4',*str(FOUR+6),'ret')[3]==b'00'*6+b'A5'+b'00'*57
        assert sizes(x)==(MAX,FOUR)
        press(x,'home','delete','delete','c','d')
        change(FOUR,b'\xcd');put(MAX,raw())
        press(x,'c',*'copy',mode=17)
        put(MAX,raw(),row=1)
        press(x,'up','s',*str(FOUR+1))
        blocks.clear();change(FOUR,b'\xcd')
        put(FOUR+1,raw())
        press(x,'s',*str(MAX));put(MAX,raw())
        assert press(x,'ret','f7')[3]==b'00'*63
        assert press(x,'f4',*str(FOUR),'ret')[3]==b'CD'+b'00'*63
        press(x,'esc','s','3');put(3,b'hel'.ljust(4096,b'\0'),0)
        press(x,'k',mode=12,note=b'Verified')
    o.check()
    with live(m) as x:
        mount(x);a.disks(x)
        assert press(x,'ret')[3]==b'hel'
        assert press(x,'esc','down','ret','f7')[3]==b'00'*62+b'FE'
        assert sizes(x)==(MAX,MAX-63)
        print('COLD',*sizes(x),'FE')
        assert press(x,'f4',*str(pos),'ret')[3]==b'5A'+b'00'*63
        assert press(x,'f4',*str(FOUR),'ret')[3]==b'CD'+b'00'*5+b'A5'+b'00'*57
        print('COLD',pos,'5A',FOUR,'CD',FOUR+6,'A5')
    o.check()
    print('PASS full unsigned length, sparse windows, copy, truncation, regrowth, scrub and restart')

if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td)) as m:test(m)
