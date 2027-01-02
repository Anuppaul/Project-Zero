"""Reproduce cache boundaries against the signed native interpreter using
a synthetic clock and raw wire fixtures, independently of the guest tests."""
from wire44af1 import Test,interpreter,unpack,sign44af1,javascript
from policy44af1 import *

def emit(a):
    for name,mode in [('start',-17),('wire',-4),('decide',-18),('store',-16)]:
        a.l(name)
        a.h('4889a5'+d(SP)+'488d9d'+d(FIRST))
        if mode==-16:
            a.h('8b85'+d(HEADLEN)+'4c8d8405'+d(API_BODY)+'448b8d'+d(USED)+'4129c1')
        a.h('48c7c6'+d(mode&0xffffffff))
        a.r('e8','js_entry')
        if mode in (-4,-16):a.h('31c0')
        a.h('c3')
    a.l('failed');a.h('488ba5'+d(SP)+'6aff58c3')
    javascript(a)

def run():
    assert unpack(sign44af1.release()[1][sign44af1.NAME]).count(interpreter())==1
    t=Test(emit,['start','wire','decide','store'])
    def put(k,n):t.put(k,struct.pack('<I',n))
    def word(k):return struct.unpack_from('<I',t.mem,k)[0]
    put(ACTIVE,FIRST);put(KIND,4);t.put(NAME,b'atlas.test\0')
    def start(path=b'/item',now=1,post=0):
        t.put(FIRST,bytes(2048))
        t.put(FIRST+64,b'"'+path+b'"');put(FIRST+28,len(path)+1)
        put(FIRST+384,post);put(FAKE_NOW,now)
        return t.run('start')
    def wire():
        req=b'GET /item HTTP/1.1\r\nHost: atlas.test\r\n\r\n'
        put(RLEN,len(req));t.put(REQUEST,req)
        assert t.run('wire')==0
        return bytes(t.mem[REQUEST:REQUEST+word(RLEN)])
    def reply(fields=b'',body=b'Body',code=200):
        header=b'HTTP/1.1 %d Demo\r\n'%code+fields+b'\r\n'
        t.put(API_BODY,header+body+bytes(64))
        put(HEADLEN,len(header));put(USED,len(header)+len(body));put(FORMAT,code)
        return t.run('decide')
    def store(fields,body=b'Body',code=200):
        assert reply(fields,body,code)==0
        assert t.run('store')==0
    def result():
        base=STRINGS+word(FIRST+36)
        return word(base-PREFIX),bytes(t.mem[base+4:base+4+word(base)])
    def path():
        return bytes(t.mem[FIRST+65:FIRST+64+word(FIRST+28)])
    ttl=b'cache-control: max-age=2\r\n'
    tags=b'etag: "Ref-A"\r\nlast-modified: Tue, 02 Jan 2024 08:00:00 GMT\r\n'
    assert start()==0
    store(ttl+tags)
    assert result()==(200,b'Body')
    assert start(now=200)==1 and result()==(200,b'Body')
    assert start(now=201)==0
    assert b'If-None-Match: "Ref-A"\r\nIf-Modified-Since: Tue, 02 Jan 2024 08:00:00 GMT\r\n' in wire()
    store(b'etag: "Ref-A"\r\n',b'',304)
    assert result()==(200,b'Body') and start(now=400)==1 and start(now=401)==0
    assert b'If-None-Match:' in wire()
    assert reply(b'etag: "Wrong"\r\n',b'',304)==0 and t.run('store')==-1
    assert start(now=410)==0 and b'If-' in wire()
    store(ttl,b'New')
    assert start(now=411)==1 and result()==(200,b'New')
    assert start(b'/item?x',411)==0 and b'If-' not in wire()
    assert start(post=1)==0 and start()==0 and b'If-' not in wire()
    print('PASS expiry boundaries, two validators, merged 304, mismatched ETag refusal, replacement, path and POST invalidation')
    for i,field in enumerate([b'no-store',b'private',b'max-age=-1',b'max-age=9999999',b'max-age=2, no-store',b'max-age=10\r\nvary: Accept',b'max-age=10\r\nset-cookie: name=value',b'max-age=3\r\ncache-control: no-cache',b'max-age=2\r\nage: 10']):
        pathkey=b'/exclude%d'%i
        assert start(pathkey)==0
        store(b'cache-control: '+field+b'\r\n'+tags)
        assert start(pathkey)==0 and b'If-' not in wire(),field
    for i in range(9):
        assert start(b'/row%d'%i)==0
        store(ttl)
    assert start(b'/row0')==0 and start(b'/row1')==1
    t.put(COOKIES+32,b'\1')
    assert start(b'/row1')==0
    t.put(COOKIES+32,b'\0')
    print('PASS nine exclusion policies, bounded eviction and cookie bypass')
    for code in REDIRECTS:
        assert start(b'/dir/page',post=1)==0
        assert reply(b'location: sibling\r\n',code=code)==1 and path()==b'/dir/sibling'
        assert t.mem[FIRST+384]==int(code in (307,308))
        assert reply(b'location: https://atlas.test/a?b=1\r\n',code=code)==1 and path()==b'/a?b=1'
    for bad in (b'',b'//atlas.test/x',b'http://atlas.test/',b'https://other.test/',b'https://atlas.test.other/',b'/a\r\nlocation: /b',b'/'*315,b'/a b',b'/a"z'):
        assert start()==0 and reply(b'location: '+bad+b'\r\n',code=302)==-1,bad
    assert start()==0 and reply(code=302)==-1
    assert start()==0
    for i in range(9):
        assert reply(b'location: /loop\r\n',code=302)==(1 if i<8 else -1)
    print('PASS five method policies, absolute and sibling targets, ten destination refusals, eight-hop ceiling')

    for header,required,excluded in [(b'etag: "Only"\r\n',b'If-None-Match: "Only"',b'If-Modified-Since:'),
       (b'last-modified: Tue, 02 Jan 2024 08:00:00 GMT\r\n',b'If-Modified-Since: Tue',b'If-None-Match:')]:
        assert start(b'/one')==0
        store(header)
        assert start(b'/one')==0
        request=wire()
        assert required in request and excluded not in request
        store(b'cache-control: no-store\r\n',b'',304)
        assert result()==(200,b'Body') and start(b'/one')==0 and b'If-' not in wire()
    for validator in [b'A'*257,b'a\tb',b'',b'a\x01',b'A'*256]:
        assert start(b'/long')==0
        store(b'etag: '+validator+b'\r\n')
        assert start(b'/long')==0
        assert (b'If-None-Match:' in wire())==(len(validator)==256)
    # A concurrent mutation changes the generation while a GET is pending.
    assert start(b'/pending')==0
    put(GEN,word(GEN)+1)
    store(ttl)
    assert start(b'/pending')==0
    # A streaming sink and native file submitter must not follow an
    # intermediate response. The transfer owner is a workspace offset.
    assert start()==0
    put(FIRST+16,1)
    assert reply(b'location: /else\r\n',code=301)==-1
    put(ARM,2);put(JOB,FIRST)
    assert start(post=1)==0 and reply(b'location: /else\r\n',code=307)==-1
    put(ARM,0)
    print('PASS independent validators, 304 no-store eviction, five validator boundaries, stale generation and two non-buffered refusals')
    from durable44af1 import DISK,SIZE,DATA
    def reset():
        put(ROOT,0);put(NEXT,0);put(HIGH,0)
        t.put(LONG,bytes(4096))
    def disk():return bytes(t.mem[DISK:DISK+SIZE])
    reset()
    assert start(b'/saved')==0
    payload=b'Q'*(SIZE-DATA-len(b'Demo')-len(b'"Ref-A"'))
    store(b'etag: "Ref-A"\r\n',payload)
    saved=disk()
    assert saved.startswith(b'ZC01') and saved.endswith(payload)
    reset()
    t.put(NAME,b'other.test\0')
    assert start(b'/saved')==0 and b'If-' not in wire()
    t.put(NAME,b'atlas.test\0')
    assert start(b'/saved?')==0 and b'If-' not in wire()
    for k in range(11):
        t.put(DISK,saved);t.put(DISK+100+k*2,b'\xff\xff')
        assert start(b'/saved')==0 and b'If-' not in wire() and word(HIGH)==0
    t.put(DISK,saved)
    assert start(b'/saved')==0 and b'If-None-Match: "Ref-A"' in wire()
    store(b'etag: "Ref-A"\r\n',b'',304)
    assert result()==(200,payload) and disk()==saved
    reset()
    assert start(b'/saved')==0 and b'If-' in wire()
    store(b'etag: "Ref-A"\r\n',payload+b'X')
    assert disk()==bytes(SIZE)
    t.put(DISK,saved)
    assert start(post=1)==0 and disk()==bytes(SIZE)
    print('PASS serialized limit, oversized replacement, 11 corrupt lengths, different host and query, revalidation and POST eviction')
    import time,statistics
    assert start(b'/timed')==0
    store(ttl)
    samples=[]
    for _ in range(21):
        put(FIRST+28,7)
        begin=time.perf_counter_ns()
        for _ in range(1000):
            put(FIRST+28,7)
            assert t.run('start')==1
        samples.append((time.perf_counter_ns()-begin)/1000)
    print('Host cache lookup with Python slot reset and ABI, 21 batches of 1000, median ns per operation',round(statistics.median(samples),1))

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
