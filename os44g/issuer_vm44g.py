"""VM-only driver for the exact public path verifier and signed DER vectors.

A disposable application prepends a test driver to the release transport.
It verifies both real intermediates, then checks a changed certificate.
The direct server has an unrelated private issuer and must never obtain HTTP.
"""
from session44g import *
from fixture44g import origin,patch
import sign44g,application44g as app,authority44g as auth,native44g,hashlib,sys
from verify44e import type_in
from layout44g import Bytes,WORK,previous,SCAN,d,TIME
RESULT=0xf0000

def test_driver(vectors):
    original=app.transport
    def with_vectors(a):
        # Prefix a wrapper and append the unchanged transport with local
        # relative jumps. Expose only its start entry to the wrapper.
        a.l('driver_start')
        for i,der in enumerate(vectors):
            a.r('488d35','vector'+str(i))
            a.h('488dbd'+d(auth.CHAIN)+'b9'+d(len(der))+'f3a4 c785'+d(auth.CHAIN_N)+d(len(der)))
            a.r('e8','x1_chain')
            a.h('8985'+d(RESULT+i*4))
        a.h('c785'+d(RESULT+12)+'49535247')
        a.r('e9','driver_tls')
        for i,blob in enumerate(vectors):
            a.l('vector'+str(i));a.raw.extend(blob)
        while len(a.raw)%16:a.h("90")
        offset=len(a.raw)
        original(a)
        a.labels['driver_tls']=a.labels['start_tls']
        a.labels['start_tls']=a.labels['driver_start']
        check=Bytes();original(check)
        native=check.finish()
        assert bytes(a.finish()[offset:])==native
    return with_vectors

def run(certpaths):
    reference=Bytes();app.transport(reference)
    buf=reference.finish()
    assert buf in sign44g.release()[1][sign44g.NAME]
    print('PASS exact release transport bytes',len(buf),hashlib.sha256(buf).hexdigest())
    der=[Path(p).read_bytes() for p in certpaths]
    assert len(der)==2
    for b,p in zip(der,auth.ANCHORS['issuers']):assert hashlib.sha256(b).hexdigest()==p['digest']
    der.append(der[-1][:-1]+bytes([der[-1][-1]^1]))
    policy=auth.ANCHORS
    with origin(b'<body>Untrusted</body>') as (port,requests),patch.object(auth,'ANCHORS',policy),patch.object(app,'transport',test_driver(der)):
        test_release=sign44g.verify(sign44g.issue())
        print('Disposable signed application with public intermediate test driver')
        with patch.object(sign44g,'release',lambda:test_release),machine({}) as (m,pkg,medium,o):
            oracle=lab.Oracle(m.raw)
            with rig.live(m) as x:
                install(x,oracle,pkg)
                b=Session(x,launch(x,pkg))
                x.key('f1');x.key('f2');x.key('esc')
                state=type_in(b,'atlas.test')
                result=struct.unpack('<iii4s',x.g.memory(x.p+previous.PHYSICAL+SCAN+RESULT,16))
                print('Issuer return codes and completion marker',result)
                assert result==(0,0,-1,b'ISRG')
                assert state[3]==7 and not requests and x.u(previous.PHYSICAL+SCAN+app.ERROR)==7
                print('PASS ISRG Root X1 verifies R12 + R13 in VM, altered intermediate rejected, private server refused before HTTP')
                close(x);catalog(x,oracle);m.raw=x.g.disk.read_bytes()
            o.check()
            assert lab.m.nv(m.state)==oracle.digest() and (m.path/'nv.img').read_bytes()==medium
            print('PASS issuer VM, media and TPM')
if __name__=='__main__':run(sys.argv[1:])
