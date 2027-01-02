"""Isolate the signed evaluator, excluding parsing, display, VM and networking."""
from scriptpolicy44af1 import *
from znbee44af1 import MAGIC
from statistics import median
from time import perf_counter_ns

def bench():
    raw=interpreter()
    assert unpack(release()[1][NAME]).count(raw)==1
    field=raw.index(MAGIC)+16
    entry=field+4+struct.unpack_from('<i',raw,field)[0]
    rounds=100000
    def wrapper(a):
        # Pass the same bound function and 1..rounds into both paths.
        a.l('batch')
        a.h('4889a5'+d(SP)+'488d9d'+d(POOL)+'41bc'+d(rounds)+'4531ed')
        a.l('again');a.h('4489e0');a.r('e8','operation')
        a.h('4898 4901c5 41ffcc');a.r('0f85','again')
        a.h('4c89ad'+d(ZN+32)+'31c0 c3')
        a.raw.extend(raw[:entry]);a.l('operation');a.raw.extend(raw[entry:])
        a.h('488ba5'+d(SP)+'6aff58c3')
    t=Test(wrapper,['batch'])
    assert t.code[:].count(raw)==1
    source=Test(emit,['unit'])
    for op,plan,expected in [('+',1,1),('-',2,-1),('*',3,0)]:
        body=('<script>const f=a=>b=>b'+op+'a;const q=f(7);</script>').encode()
        source.put(FOCUS,bytes(0x5000))
        source.put(PATH,b'/bench\0')
        source.put(END,struct.pack('<I',len(body)))
        source.put(HTML,struct.pack('<Q',source.base+HTTP))
        start=0x200000+HTTP
        source.arena[start:start+len(body)+64]=body+bytes(64)
        assert source.run('unit')==0
        loc,kind=struct.unpack_from('<II',source.mem,VARS+24+16)
        assert kind==25 and not loc%512 and loc<512*CELLS
        t.put(POOL,bytes(source.mem[POOL+loc:POOL+loc+512]))
        assert struct.unpack_from('<4I',t.mem,POOL)==(3,2,7,plan)
        totals=[[],[]]
        for trial in range(55):
            for selected in [trial%2,1-trial%2]:
                t.put(POOL+12,struct.pack('<I',plan*selected))
                t.put(ZN,bytes(16))
                start=perf_counter_ns()
                status=t.run('batch')
                elapsed=perf_counter_ns()-start
                assert status==0
                total=rounds*(rounds+1)//2
                target=total+expected*7*rounds if expected else total*7
                assert struct.unpack_from('<q',t.mem,ZN+32)[0]==target
                assert struct.unpack_from('<2I',t.mem,ZN+8)==((0,rounds) if selected else (rounds,0))
                if trial>=5:totals[selected].append(elapsed/rounds)
        print('PASS',op,'50 alternating paired batches of',rounds,'host ns/call median and p95, record then specialized',
              [(round(median(s),3),round(sorted(s)[47],3)) for s in totals])
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    bench()
