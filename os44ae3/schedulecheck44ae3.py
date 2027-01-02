"""Exercise the signed scheduler with a deterministic external resource buffer."""
from script44ae3 import *
from extent44ae3 import unpack
from resources44h import COUNT_H

def fixture(a):
    a.l('unit');a.h('4889a5'+d(SP));a.r('e8','compose');a.h('31c0c3')
    a.l('target_end');a.h('31c0c3')
    # Supply one immutable body per trial, no sockets or TLS in this host check.
    a.l('transfer');a.h('c785'+d(HEADLEN)+d(0)+'8b85'+d(0x1300)+'8985'+d(USED)+'c3')
    a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    # Bytes uses the v8 subresource budget by default. Use the same
    # count instruction as the signed Web profile so that request 17
    # reaches the scheduler instead of failing in the legacy loader.
    from unittest.mock import patch
    prefix='8985'+d(KIND)+'ff85'+d(COUNT_H)+'83bd'+d(COUNT_H)
    assert unpack(release()[1][NAME]).count(bytes.fromhex(prefix+'20'))==1
    emit_bytes=a.h
    def record(chunk):
        emit_bytes(prefix+'20' if chunk==prefix+'10' else chunk)
    with patch.object(a,'h',record):resources(a)

def run():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(fixture,['unit'])
    def check(code,ext='',expected=None,transfers=0):
        raw=b'<p id="out">old</p>'+code.encode()
        t.put(FOCUS,bytes(0x5000))
        t.put(PATH,b'/checks?a=b\0')
        t.put(END,struct.pack('<I',len(raw)))
        t.put(HTML,struct.pack('<Q',t.base+HTTP+4096))
        off=0x200000+HTTP
        payload=ext.encode()
        assert len(payload)<4000
        t.arena[off:off+len(payload)]=payload
        off+=4096
        t.arena[off:off+len(raw)+64]=raw+bytes(64)
        t.put(0x1300,struct.pack('<I',len(payload)))
        status=t.run('unit')
        if expected is None:
            assert status==-1,code
            return struct.unpack_from('<I',t.mem,COUNT_H)[0]
        assert status==0,code
        end=struct.unpack_from('<I',t.mem,END)[0]
        doc=t.arena[0x100000:0x100000+end]
        assert b'<p id="out">'+str(expected).encode()+b'</p>' in doc,(code,doc[-128:])
        assert struct.unpack_from('<I',t.mem,COUNT_H)[0]==transfers
        assert struct.unpack_from('<I',t.mem,LIFE)[0]==2
    paint='document.getElementById("out").textContent='
    pre='<script>let n=1;window.onload=()=>{'+paint+'n;};</script>'
    post='<script>n*=4;</script>'
    for flag,n in [('defer',6),('async',12),('async defer',12),('defer async',12),
                   ('defer="defer"',6),('type="text/javascript" defer',6),('DEFER',6),
                   ('data-x="defer"',12),('type="application/javascript"',12),('',12),
                   ('type="application/json"',4),('integrity="unsupported"',4)]:
        check(pre+'<script '+flag+' src="/a.js"></script>'+post,'n+=2;',n,int(n!=4))
    print('PASS 12 attribute combinations with external transfer counts')
    src='<script defer src="/a.js"></script>'
    for n in range(1,17):
        check(pre+src*n+post,'n++;',4+n,n)
    assert check(pre+src*17+post,'n++;')==17
    async_src='<script async src="/a.js"></script>'
    check(pre+async_src*32+post,'n++;',132,32)
    assert check(pre+async_src*33+post,'n++;')==33
    print('PASS 32 delivered async resources and overall request limit')
    print('PASS deferred queue lengths 1 through 16 and refusal on the next transfer')
    for flag in ['defer','async','defer async','type="text/javascript"']:
        check(pre+'<script '+flag+'>n+=2;</script>'+post,expected=12)
    check(pre+'<script type="application/json">n=0;</script>',expected=1)
    check(pre+'<script>window.onload=null;</script>',expected='old')
    check(pre+'<script>window.onload=function(){'+paint+'document.readyState;};</script>',expected='complete')
    check('<script>'+paint+'window.document.readyState;</script>',expected='loading')
    check('<script>document.addEventListener("DOMContentLoaded",()=>{'+paint+'document.readyState;});</script>',expected='interactive')
    check(pre+'<script>document.onreadystatechange=()=>{n=n*10+2;};document.addEventListener("DOMContentLoaded",()=>{n=n*10+3;});</script>',expected=1232)
    check(pre+src*2+post,'n=n*10+5;queueMicrotask(()=>{n=n*10+6;});',45656,2)
    check(pre+src,'n=location.pathname.length;',7,1)
    print('PASS inline flags, inert data, replacement, cancellation, states, event order, microtasks and preserved path')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
