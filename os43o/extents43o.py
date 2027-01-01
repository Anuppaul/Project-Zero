"""Force 41 separate physical runs and four dynamically allocated metadata rows."""
from lab43o import *
from repair43i import flip

def expanded(a):
    # Independent representation of the published directory.
    raw=bytes(41*4096)
    a.version=b'PZFSN001'
    a.records[0]=(b'f0',1,41,len(raw),0,hashlib.sha256(raw).digest())
    old=a.nv
    a.commit()
    struct.pack_into('<I',a.meta,512+124,1)
    tail=list(range(3,82,2))
    for i in range(4):
        block=tail[13*i:13*i+13]
        pos=512+128*(1023-i)
        struct.pack_into('<III4xB',a.meta,pos,3,1,len(block),64)
        for ix,page in enumerate(block):
            struct.pack_into('<II',a.meta,pos+24+ix*8,page,1)
    a.nv=hashlib.sha256(old+hashlib.sha256(a.meta).digest()).digest()
    a.receipt=a.receipt.rsplit(' ',1)[0]+' '+sha(a.meta)

def test(m):
    o=Model(m);o.execute('format')
    a=Audit(o)
    with live(m) as x:
        mount(x)
        press(x,'g','8','2','ret',mode=12)
        a.cap=82;a.commit();a.record();a.disks(x)
        def wait(check):
            start=time.monotonic()
            while not check():
                assert time.monotonic()-start<10,ui(x)
                time.sleep(.002)
        def fast(*keys):
            for key in keys:
                before=x.u(U+192)
                x.send(key,True)
                try:wait(lambda:x.u(U+192)>before)
                finally:x.send(key,False)
        def list_at(gen,idx):
            wait(lambda:x.u(U+128)==12 and not x.u(U+0xe10) and
                 x.u(U+0xe20)==gen and x.u(U+0xe28)==idx)
        def check():
            assert x.g.memory(x.p+k.M,SLOT)==a.meta
            assert x.g.memory(x.p+k.ROOT,32)==a.nv
            print('MAP',a.gen,a.nv.hex(),flush=True)
        for i in range(81):
            name='f'+str(i)
            fast('n',*name,'ret');list_at(i+3,i)
            a.put(i,name.encode(),0,bytes(4096));check()
        a.disks(x)
        for idx in range(79,-1,-1):
            fast('up');list_at(a.gen,idx)
        for step,row in enumerate(range(1,81,2),1):
            for index in range(1,step+1):
                fast('down');list_at(a.gen,index)
            fast('delete','ret');list_at(a.gen+1,0)
            del a.records[row]
            a.commit();a.record();check()
        a.disks(x)
        press(x,'s',*str(41*4096),'ret',mode=12)
        expanded(a);a.record();a.disks(x)
        assert ui(x)[1][6]==41
        print('EXTENDED',a.gen,ui(x)[1][6],*[
            x.u(k.ENT+128*r+8) for r in (1023,1022,1021,1020)],a.nv.hex())
    o.check()
    pos=(FIRST+DATA)*512+82*4096-1
    flip(m.disk,pos)
    with live(m) as x:
        mount(x)
        assert press(x,'ret','f7',note=b'Replica read')[3]==b'00'*64
        assert sizes(x)==(41*4096,41*4096-64)
        press(x,'esc','k',mode=12,note=b'Verified')
        a.disks(x)
        print('LAST_RUN',pos,lab.counters(x.g,'release')[0],lab.counters(x.g,'replica')[0])
        press(x,'s','1','ret',mode=12)
        a.put(0,b'f0',1,bytes(4096),area=0);a.disks(x)
        assert not any(a.meta[512+1020*128:])
        print('RELEASED',a.gen,4,a.nv.hex())
    o.check()
    print('PASS 41 runs, overflow, cold read, last-run repair, metadata reclamation')
if __name__=='__main__':
    with platform('tcg'),lab.profile(),tempfile.TemporaryDirectory() as td,fixture(Path(td),131072) as m:test(m)
