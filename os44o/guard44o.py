"""UI regression for a rejected handler, focus changes and two-field submission."""
from interactive44o import origin,patch,sign44o,Session,lab,rig,machine,install,launch,catalog,close,type_in,Path,sys,struct,previous
import time

def run():
    page=b"""<body><p id="out">Initial value</p>
    <button onclick="n++;counts.stats[0].n++;fees.push({x:3});while(n<50){fees.push([{x:n}]);n++;}const u=document.createElement('p');u.textContent='Should roll back';document.body.appendChild(u);document.getElementById('out').textContent='Changed';n=2/0;">Invalid update</button>
    <button onclick="counts.stats[0].n+=fees.length+n-8;document.getElementById('out').textContent='New count ' + counts.stats[0].n;">Increment</button>
    <form action="/route"><input name="first" placeholder="Start"><input name="last" placeholder="Finish"><button>Submit</button></form>
    <form method="post" action="/post"><button>Unsupported method</button></form>
    <script>let n=6;let counts={stats:[{n:6}]};let fees=[1,'boat',true];</script></body>"""
    expected=b'/route?first=a%2Fb&last=two+words'
    site={b'/':(b'text/html',page),expected:(b'text/html',b'<body><p>Route received</p></body>')}
    with origin(site) as (port,requests):
        signed=sign44o.verify(sign44o.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44o,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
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
                from extent44o import PAGES_N,abi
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
                print('PASS POST refused, Esc ended edit without losing value')
                assert click(b'Submit')[3]==10
                assert [req.split()[1] for _,_,req in requests]==[b'/',expected]
                assert b'Route received' in commands()
                print('PASS two-field GET, slash and space encoding, exact request target')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS guard VM, disk and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run()
