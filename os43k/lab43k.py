"""R43-K external fixture. Ordinary keys wait for completion unless testing overlap."""
import native43k as k
import lab43j as old
from lab43j import *
from contextlib import contextmanager
@contextmanager
def fixture(path,n=196613):
    with patch.object(old,'j',k),old.fixture(path,n) as m:yield m
def settle(x,timeout=180):
    x.wait(lambda: not x.u(U+0xe10) and x.u(U+128)!=21,'job result',timeout)
    beat=x.u(U+64)
    x.wait(lambda:x.u(U+64)>=beat+3 and not x.u(U+0xe10) and x.u(U+128)!=21,'shell cycle',timeout)
@contextmanager
def live(m,*args,**kwargs):
    with old.live(m,*args,**kwargs) as x:
        x.direct=x.key
        def key(name,*a,**kw):
            x.direct(name,*a,**kw)
            settle(x)
        x.key=key
        yield x
