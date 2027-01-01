"""Exercise the exact per-file limit, truncation, suffix clearing and reopen."""
from lab43j import *
def test(m):
    o=Model(m)
    o.execute('format')
    with live(m) as x:
        wait=x.wait
        x.wait=lambda test,what,seconds=45:wait(test,what,max(seconds,150))
        mount(x)
        press(x,'g',*str(o.max))
        commit(x,o,'grow',size=o.max)
        press(x,'n','z');commit(x,o,'put',b'z')
        press(x,'ret','f2','c','3','a','9');commit(x,o,'put',b'z',b'\xc3\xa9')
        press(x,'s',*str(j.SIZE+1),'ret',mode=15,note=b'Invalid name')
        press(x,'esc','s',*str(j.SIZE))
        data=b'\xc3\xa9'.ljust(j.SIZE,b'\x00')
        commit(x,o,'put',b'z',data)
        assert press(x,'ret',mode=14)[3]==data[:64].hex().upper().encode()
        end=press(x,'f7',mode=14)
        assert end[1][2]==j.SIZE-64 and end[3]==b'00'*64
        press(x,'backspace','backspace','f','f')
        data=data[:-1]+b'\xff'
        commit(x,o,'put',b'z',data)
        print('MAXFILE',len(data),sha(data),flush=True)
    o.check()
    with live(m) as x:
        mount(x);visible(x,o)
        assert press(x,'ret','f7',mode=14)[3]==b'00'*63+b'FF'
        press(x,'esc','s','1');commit(x,o,'put',b'z',b'\xc3')
        press(x,'s','2');commit(x,o,'put',b'z',b'\xc3\0')
        assert press(x,'ret',mode=14)[3]==b'C300'
        press(x,'esc','s','0');commit(x,o,'put',b'z')
    o.check()
    o.execute('get',b'z')
    print('PASS 64 MiB exact limit, last byte, cold boot, shrink, regrowth and empty file')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),393221) as m:test(m)
