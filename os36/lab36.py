"""R36 VM plumbing on the existing R34 lab. No guest state injection."""
import gui36 as z
import sys
sys.path.insert(0,str(z.HERE.parent/'os34'))
import verify as t
from unittest.mock import patch
from scene36 import STATE,LIVE,SNAP,VIDEO,BACK,END
import struct,time,contextlib,tempfile
m,b,v=t.m,t.b,t.v
f=z.f
def medium(mode,ps,raw=None):
    with patch.object(m,'boot_packages',z.boot):
        return m.medium(mode,ps,raw)
def fb(g,p):
    magic,state,bdf,lfb,w,h,bpp,stride,length=struct.unpack('<8s8Q',g.memory(p+VIDEO,72))
    assert (magic,state,w,h,bpp,stride,length)==(b'PZDIS001',1,640,480,32,2560,1228800)
    assert t.qwords(g,p+STATE+8,1)[0]>=1
    ids=[d for bus in g.qmp('query-pci') for d in bus['devices'] if d['id']['device']==0x1111 and d['id']['vendor']==0x1234]
    assert len(ids)==1
    dev=ids[0]
    assert bdf==0x80000000|(dev['bus']<<16)|(dev['slot']<<11)|(dev['function']<<8)
    assert any(r['bar']==0 and r['address']==lfb and r['size']>=length for r in dev['regions'])
    return lfb
@contextlib.contextmanager
def profile():
    read=b.q
    def observed(g,p,i):
        value=read(g,p,i)
        if i==0x380048 and not value:check_manager(g,p)
        return value
    original=v.c.expected_map
    def expected(base,sections,p,d):
        limited={**sections,'.data':(z.records.MAPPED,*sections['.data'][1:])}
        return original(base,limited,p,d)
    with patch.object(v.c,'expected_map',expected),patch.object(b,'q',observed),patch.object(t,'image',z.image),patch.object(t,'EXTENT',END),patch.object(v,'framebuffer',fb),patch.object(m,'boot_packages',z.boot):
        yield

def check_manager(g,p):
    # Only the test manager writes completion. Report a failed request
    # immediately if it terminates, even while other tasks remain runnable.
    row=b.row(g,p,1)
    if row[6]:
        print('manager fault vector, error, PC',row[7:10])
        print('registry state, last request result, catalog generation',
              b.q(g,p,0x387008),struct.unpack('<q',g.memory(p+0x387110,8))[0],b.q(g,p,0x388008))
        print('block status',t.qwords(g,p+0x195000,16))
        raise RuntimeError('manager stopped before completion')
