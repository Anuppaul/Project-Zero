"""Exercise signed completion logic with injected body bytes, offline.
The VM tests independently check the wire, TLS and real task dispatch."""
from jobcheck44ae6 import Queue,struct,FIRST,LONG,HIGH,STRINGS
from xhr44ae6 import OBJECT_X

def verify():
    q=Queue()
    out='document.getElementById("out").textContent='
    def receive(kind,data,expression,expected,is_document=False):
        script='const x=new XMLHttpRequest();x.open("GET","/get");x.responseType="'+kind+'";x.onload=()=>{'+out+expression+';};x.send();'
        assert q.load(script)==0 and q.value()=='?'
        def put(offset,n):q.t.put(offset,struct.pack('<I',n))
        # The timer bridge invokes the same owner completion as the pump.
        # No fake network receipt is recorded.
        put(OBJECT_X+76,int(is_document))
        put(FIRST,2)
        q.t.put(FIRST+8,bytes(8))
        at=LONG+q.word(HIGH)
        q.t.put(at,struct.pack('<I',len(data))+data)
        put(HIGH,at-LONG+4+len(data))
        put(FIRST+36,at-STRINGS)
        assert q.step(9999)==1 and q.value()==expected,(kind,expression,q.value(),expected)
        assert q.step(10000)==0
    for kind in ('','text','blob','arraybuffer','json','document'):
        receive(kind,b'123','x.responseType',kind)
    receive('json',b'{"n": [5,7]}','x.response.n[1]','7')
    receive('json',b'{broken','x.response','')
    receive('json',b'null','x.response','')
    receive('document',b'<p>other</p>','x.response','')
    receive('document',b'<body><p>Delta</p></body>','x.response.querySelector("p").textContent','Delta',True)
    receive('document',b'<body><b>new</b></body>','x.response.nodeType','9',True)
    receive('blob',b'\0\r\n\xff','x.response.size','4')
    for n in (1,447,448,65535,65536,196608):
        receive('arraybuffer',bytes(n),'x.response.byteLength',str(n))
    print('PASS six responseType getters and thirteen conversion probes including invalid JSON, document MIME and 192 KiB binary length')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    verify()
