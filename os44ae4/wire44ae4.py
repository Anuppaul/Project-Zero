"""External request boundary and saturated queue checks on native interpreter bytes."""
from layout44ae4 import *
from js44ae4 import javascript,interpreter
from probe44ae4 import Test
import sign44ae4
from extent44ae4 import unpack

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
    assert unpack(sign44ae4.release()[1][sign44ae4.NAME]).count(interpreter())==1
    t=Test(emit,['send','poll'])
    def number(k,n):t.put(k,struct.pack('<I',n))
    def req(get):
        t.put(REQUEST,get)
        number(RLEN,len(get))
        if t.run('send'):return None
        n=struct.unpack_from('<I',t.mem,RLEN)[0]
        wire=bytes(t.mem[REQUEST:REQUEST+n])
        pointer,length,count,vector=struct.unpack_from('<QIIQ',t.mem,UPLOAD)
        if length:
            assert pointer==t.base+HEADER_T and n==416
            wire+=bytes(t.mem[HEADER_T:HEADER_T+length])
        for i in range(count):
            offset,size=struct.unpack_from('<II',t.mem,vector-t.base+8*i)
            wire+=bytes(t.mem[offset:offset+size])
        return wire
    t.put(NAME,b'atlas.test\0')
    number(KIND,4);number(ACTIVE,FIRST)
    get=b'GET /route HTTP/1.1\r\nHost: atlas.test\r\n\r\n'
    assert req(get)==get
    def arm(payload):
        t.put(LONG,payload)
        t.put(FIRST+384,struct.pack('<IIII',65537,len(payload),LONG,len(payload)))
    sizes=list(range(126))+[415,416,417,489,490,491,4096,65535,65536,131071,196608,350000]
    for n in sizes:
        data=(bytes(range(256))*((n+255)//256))[:n]
        arm(data)
        expected=b'POST '+get[4:-2]+b'Content-Type: text/plain;charset=UTF-8\r\nContent-Length: %d\r\n\r\n'%n+data
        assert req(get)==expected
        assert req(get)==get
    for limit in [415,416,417,480]:
        pad=b'p'*(limit-len(get))
        target=get.replace(b'/route',b'/route'+pad)
        assert req(target)==target
    print('PASS',len(sizes),'body lengths, one-shot POST, header split at 416 and large vectors')
    number(FIRST,4);number(FIRST+4,1)
    number(FIRST+2048,4);number(FIRST+2052,2)
    number(FIRST+2048+52,1)
    number(BUSY,(1<<LANES)-1)
    assert t.run('poll')==FIRST+2048
    number(FIRST+2048+52,0)
    assert t.run('poll')==0
    for k in range(LANES):
        number(BUSY,(1<<LANES)-1^(1<<k))
        assert t.run('poll')==FIRST
    print('PASS saturated pool pauses new work, permits resumed work and wakes FIFO for each free index')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
