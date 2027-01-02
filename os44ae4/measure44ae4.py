"""Host microbenchmark of signed interpreter bytes with in-memory inputs."""
from scriptpolicy44ae4 import *
from time import perf_counter_ns
from statistics import median

def measure():
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['unit'])
    def trial(body,policy,expected):
        page=b'<p id="out">old</p>'+body
        head=b'HTTP/1.1 200 OK\r\ncontent-type: text/html\r\n'+policy+b'\r\n'
        t.put(PATH,b'/checks\0')
        t.put(mem.NAME,b'atlas.test\0')
        start=0x200000+HTTP
        times=[]
        for i in range(1050):
            t.arena[start:start+len(head+page)+64]=head+page+bytes(64)
            t.put(HTML,struct.pack("<Q",t.base+HTTP+len(head)))
            t.put(FOCUS,bytes(0x5000))
            t.put(HEADLEN,struct.pack('<I',len(head)))
            t.put(END,struct.pack('<I',len(page)))
            then=perf_counter_ns()
            result=t.run('unit')
            elapsed=perf_counter_ns()-then
            end=0x100000+struct.unpack_from('<I',t.mem,END)[0]
            assert result==0 and t.arena[0x100000:end].endswith(expected),(result,i,t.arena[end-34:end],struct.unpack_from('<6I',t.mem,CSP))
            if i>=50:times.append(elapsed)
        return tuple(round(x/1000,3) for x in (median(times),sorted(times)[949]))
    text=b'document.getElementById("out").textContent=21*2;</script>'
    csp=b"content-security-policy: script-src 'nonce-Bx54'\r\n"
    tag=b'<script nonce="Bx54">'
    print('Host x86-64 composition and interpreter, microseconds including host call, 50 warmups then 1000 per input')
    for title,body,policy,expected in [
        ('ordinary',b'<script>'+text,b'',b'>42</p>'),
        ('blocked',b'<script>'+text,csp,b'>old</p>'),
        ('authorized',tag+text,csp,b'>42</p>'),
        ('module',b'<script type="module" nonce="Bx54">'+text,csp,b'>42</p>')]:
        mid,p95=trial(body,policy,expected)
        print('PASS',title,'median',mid,'p95',p95)
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    measure()
