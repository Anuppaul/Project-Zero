"""Package v7. The browser and TLS functions share only the documented entry points."""
from web44g import *
from application44e import dist
from reader44g import reader
from stream44g import framing

def transport(a):
    tls(a);framing(a);reader(a)

def network(a):
    client(a)
    inner=Bytes()
    inner.l('origin_f')
    transport(inner)
    buf=inner.finish()
    start=0
    for offset,label in sorted((inner.labels[n]-inner.labels['origin_f'],n) for n in ('start_tls','tls_step','response')):
        a.raw.extend(buf[start:offset])
        Bytes.l(a,label)
        start=offset
    a.raw.extend(buf[start:])

def program():
    with patch.object(old,'network',network):
        return old.program()

def message(ro=None):
    return dist.message(base.IDENT,7,24,2,program(),old.prev.book() if ro is None else ro,bytes(4096))
