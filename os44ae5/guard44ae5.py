"""UI regression for a rejected handler, focus changes and two-field submission."""
from interactive44ae5 import origin,patch,sign44ae5,Session,lab,rig,machine,install,launch,catalog,close,type_in,Path,sys,struct,previous
import time

def run():
    page=b"""<body><p id="out">Initial value</p>
    <button onclick="n++;counts.stats[0].n++;fees.push({x:3});while(n<50){fees.push([{x:n}]);n++;}const u=document.createElement('p');u.textContent='Should roll back';document.body.appendChild(u);document.getElementById('out').textContent='Changed';n=2/0;">Invalid update</button>
    <button onclick="counts.stats[0].n+=fees.length+n-8;document.getElementById('out').textContent='New count ' + counts.stats[0].n;">Increment</button>
    <form action="/route"><input name="first" placeholder="Start"><input name="last" placeholder="Finish"><button>Submit</button></form>
    <form method="put" action="/post"><button>Unsupported method</button></form>
    <script>let n=6;let counts={stats:[{n:6}]};let fees=[1,'boat',true];</script></body>"""
    expected=b'/route?first=a%2Fb&last=two+words'
    events=b"""<style>body > p#trace{color:teal}</style><body><p>Route received</p><p id="trace">Ready</p><section id="outer">
    <button type="button" id="go">Dispatch</button>
    <button type="button" id="stop">Stop here</button>
    <button type="button" id="now">Immediate</button></section>
    <script>let n=0;const outer=document.getElementById('outer');
    const buttons=outer.getElementsByTagName("BUTTON");
    const snap=outer.querySelectorAll(":scope > button:first-child, button + button");
    document.addEventListener('click', (event)=>{n=event.eventPhase;},true);
    outer.addEventListener('click', (event)=>{n=n*10+2;},true);
    document.getElementById('go').addEventListener('click',(event)=>{n=n*10+event.eventPhase;});
    outer.addEventListener('click',(event)=>{n=n*10+event.eventPhase;
    document.getElementById('trace').textContent=event.target.id+' '+event.currentTarget.id+' '+n+' '+buttons.length+' '+snap.length;});
    document.addEventListener('click',()=>{document.getElementById('trace').textContent+=' end';});
    document.getElementById('stop').addEventListener('click',(event)=>{event.stopPropagation();
    document.getElementById('trace').textContent='Stopped';});
    document.getElementById('now').addEventListener('click',(event)=>{event.stopImmediatePropagation();
    document.getElementById('trace').textContent='Immediate OK';});
    document.getElementById('now').addEventListener('click',()=>{document.getElementById('trace').textContent='Wrong';});
    </script></body>"""
    site={b'/':(b'text/html',page),expected:(b'text/html',events)}
    with origin(site) as (port,requests):
        signed=sign44ae5.verify(sign44ae5.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44ae5,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                def commands():
                    return x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                def click(label):
                    raw=commands()
                    i=next(i for i in range(0,len(raw),128) if raw[i+40:i+40+len(label)]==label)
                    left,top=struct.unpack_from('<II',raw,i+4)
                    print('Click',label)
                    return b.click(left+9,top+74)
                assert type_in(b,'atlas.test')[3]==10
                from extent44ae5 import PAGES_N,abi
                assert x.u(PAGES_N)==16
                before=x.u(abi.MEM+24)
                assert click(b'Invalid update')[3]==1
                assert x.u(PAGES_N)==16 and x.u(abi.MEM+24)>before
                print('PASS aborted event released growth, peak frames',before,'to',x.u(abi.MEM+24))
                assert b'Initial value' in commands() and b'Should roll back' not in commands() and b'Changed' not in commands()
                assert click(b'Increment')[3]==10
                x.wait(lambda:b'New count 7' in commands(),'committed next value',10)
                print('PASS failed handler rolled back both text and integer binding plus object fields and array length, new element and nested record')
                assert click(b'Unsupported method')[3]==1
                click(b'Start')
                for key in ['a','slash','b','esc']:b.key(key)
                assert b'a/b' in commands() and b'a/b|' not in commands()
                click(b'Finish')
                for key in 'two words':b.key('spc' if key==' ' else key)
                assert len(requests)==1
                print('PASS PUT refused, Esc ended edit without losing value')
                assert click(b'Submit')[3]==10
                assert [req.split()[1] for _,_,req in requests]==[b'/',expected]
                assert b'Route received' in commands()
                print('PASS two-field GET, slash and space encoding, exact request target')
                for label,expected_text in [(b'Dispatch',b'go outer 1223 3 3 end'),(b'Stop here',b'Stopped'),(b'Immediate',b'Immediate OK')]:
                    state=click(label)
                    x.wait(lambda:expected_text in commands(), 'paint '+repr(expected_text), 10)
                    raw=commands()
                    assert any(raw[i+40:].startswith(expected_text) and struct.unpack_from('<I',raw,i+20)[0]==0x8080 for i in range(0,len(raw),128))
                    print('Event',label,expected_text,'teal')
                    assert state[3]==10 and expected_text in commands() and b'Wrong' not in commands()
                print('PASS capture target bubble, event IDs, live and static collections, stop and immediate stop')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS guard VM, disk and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
