"""Guest verification for DBES-linked closure retention and reclamation."""
from wharf44af1 import (secrets,patch,sign44af1,Session,lab,rig,machine,install,launch,previous,
                       SCAN,PASSIVE,HEAP_PHYS,CSP,METADATA,catalog,close,twin,type_in,Path,sys,struct)
from layout44af1 import LIFE,DYN_RUNS,EVAL_RUNS

PAGE=b"""<html><body><style>
body{padding:22px;background:#eff4fd;color:#203957;font-size:16px}
section{padding:18px;background:#124844;color:white;border-radius:12px}
h1{font-size:24px;margin-bottom:7px}p{margin-bottom:9px}
</style><p>CityPass   /   Evening service</p><section><h1>Howrah Station</h1>
<p id="board">Waiting for service updates</p></section>
<script>
let sequence=0, $minutes=0;
eval("sequence=1;");
(function(){var show=true;(function(){show&&sequence++;}).call(this);})();
const update=document.createElement("script");
update.src="/next.js";
update.onload=function(){sequence=sequence*10+5;};
document.addEventListener("DOMContentLoaded",()=>{
 sequence=sequence*10+3;
 document.head.appendChild(update);
});
window.onload=()=>{
 if(sequence===2345){
  document.getElementById("board").textContent=`Next departure in ${$minutes} minutes`;
 }
};
</script></body></html>"""

PAGE=PAGE.replace(b'<script>',b'<p id="detail">Checking schedule</p><script>'+b"""
const offset=base=>minutes=>minutes+base;
const transform=n=>((n*5-3)^7)&255;
const parent={arrive:offset(5)};
const trip=Object.create(parent);
const times=[offset(12),offset(18)];
"""+b'{const dead=offset(3);}'*128+b"""
const early=trip.arrive(4);
const late=times[1](2);
const across=times[0](early);
const ticket=transform(late+across);
if(early===9){if(late===20){if(across===21){
document.getElementById("detail").textContent=`Service code: ${ticket}`;
}}}
""")
def run(out):
    out.mkdir()
    minutes=secrets.randbelow(17)+3
    script=b'sequence=sequence*10+4;$minutes=%d;'%minutes
    assets={b'/':(b'text/html',PAGE),b'/next.js':(b'text/javascript',script)}
    with twin(assets) as (_,requests):
        signed=sign44af1.verify(sign44af1.issue())
        print('Disposable signed build for a private direct TLS origin')
        with patch.object(sign44af1,'release',lambda:signed),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg),out)
                x.key('f1');x.key('f2');x.key('esc')
                type_in(b,'atlas.test')
                area=previous.PHYSICAL+SCAN
                counters=tuple(x.u(area+k) for k in (PASSIVE,EVAL_RUNS,DYN_RUNS))
                print('Mode, evaluations, dynamic executions',counters,b.web())
                assert b.web()[3]==10 and counters==(0,1,1)
                assert x.u(HEAP_PHYS+LIFE-METADATA)==2 and x.u(HEAP_PHYS+CSP-METADATA)==0
                assert [r.split()[1] for _,_,r in requests]==list(assets)
                text=f'Next departure in {minutes} minutes'.encode()
                assert text not in PAGE+script
                assert text in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                from layout44af1 import ZN,RUNS,FREED
                metrics=tuple(x.u(area+ZN+4*i) for i in range(4))
                runs,freed=(x.u(HEAP_PHYS+k-METADATA) for k in (RUNS,FREED))
                print('ZNBEE',metrics,'collections',runs,'freed',freed)
                assert metrics==(2,131,1,3) and runs>=3 and freed>=90
                result=f'Service code: {((41*5-3)^7)&255}'.encode()
                assert result not in PAGE and result in x.g.memory(x.p+previous.FROZEN,b.web()[15]*128)
                print('PASS retained closures through prototype and array, temporary captures reclaimed',result)
                b.capture('departure')
                print('PASS evaluation, nested call, DOMContentLoaded insertion, external execution, callback and window load',text)
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS runtime guest, media and TPM')

if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    run(Path(sys.argv[1]))
