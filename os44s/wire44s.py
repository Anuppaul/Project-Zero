"""External request boundary and saturated queue checks on native interpreter bytes."""
from layout44s import *
from js44s import javascript,interpreter
from probe44s import Test
import sign44s
from extent44s import unpack

def emit(a):
    for name,mode in (('send',-4),('poll',-1)):
        a.l(name)
        a.h('4889a5'+d(SP)+'48c7c6'+d(mode & 0xffffffff))
        a.r('e8','js_entry')
        if mode==-4:a.h('31c0')
        a.h('c3')
    a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    javascript(a)

def run():
    assert unpack(sign44s.release()[1][sign44s.NAME]).count(interpreter())==1
    t=Test(emit,['send','poll'])
    def number(k,n):t.put(k,struct.pack('<I',n))
    def req(get):
        t.put(REQUEST,get)
        number(RLEN,len(get))
        if t.run('send'):return None
        n=struct.unpack_from('<I',t.mem,RLEN)[0]
        return bytes(t.mem[REQUEST:REQUEST+n])
    t.put(NAME,b'atlas.test\0')
    number(KIND,4);number(ACTIVE,FIRST)
    get=b'GET /route HTTP/1.1\r\nHost: atlas.test\r\n\r\n'
    assert req(get)==get
    for n in range(125):
        data=bytes(range(n))
        t.put(FIRST+384,bytes([n+1,0,0,0])+data)
        expected=b'POST '+get[4:-2]+b'Content-Type: text/plain;charset=UTF-8\r\nContent-Length: %d\r\n\r\n'%n+data
        assert req(get)==expected
        assert req(get)==get
    for limit in [415,416,417]:
        t.put(FIRST+384,bytes([125,0,0,0])+data)
        pad=b'p'*(limit-len(expected))
        wire=req(get.replace(b'/route',b'/route'+pad))
        assert wire==(expected.replace(b'/route',b'/route'+pad) if limit<=416 else None)
    print('PASS all 125 body lengths, one-shot POST, exact TLS writer limits 415 416 417')
    number(FIRST,4);number(FIRST+4,1)
    number(FIRST+2048,4);number(FIRST+2052,2)
    number(FIRST+2048+52,1)
    number(BUSY,255)
    assert t.run('poll')==FIRST+2048
    number(FIRST+2048+52,0)
    assert t.run('poll')==0
    for k in range(8):
        number(BUSY,255^(1<<k))
        assert t.run('poll')==FIRST
    print('PASS saturated pool pauses new work, permits resumed work and wakes FIFO for each free index')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
