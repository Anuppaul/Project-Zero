"""Drive the signed document snapshot entry points with inert memory records."""
from script44ae4 import Test,interpreter,javascript,d,struct,release,NAME
from extent44ae4 import unpack
from selection44ae4 import IDENTIFIER,APPROVED,PICK,PARTS,COUNT_V,NEXT_V,BLOCK,SLICE_W,SIZE_W
from layout44ae4 import FIRST,STRINGS,HIGH,LONG_END,LONG,SP

def verify():
    def emit(a):
        for i,n in enumerate(['share','capture','publish'],11):
            a.l(n)
            a.h('4889a5'+d(SP)+'488d9d'+d(FIRST)+'48c7c6'+d(-i))
            a.r('e9','js_entry')
        a.l('failed');a.h('488ba5'+d(SP)+'6afe58 c3')
        javascript(a)
    assert unpack(release()[1][NAME]).count(interpreter())==1
    t=Test(emit,['share','capture','publish'])
    def put(n,v):t.put(n,struct.pack('<I',v))
    def get(n):return struct.unpack_from('<I',t.mem,n)[0]
    def data(n):
        pos=STRINGS+get(n)
        return bytes(t.mem[pos+4:pos+4+get(pos)])
    put(COUNT_V,4)
    items=[(b'route%d.bin'%i,bytes(range(256))*(i+1)+bytes([i])) for i in range(4)]
    put(SIZE_W,sum(len(b) for _,b in items))
    for i,(name,b) in enumerate(items):
        put(PARTS+i*256+4,len(b))
        t.put(PARTS+i*256+224,name+b'\0')
    assert t.run('share')==-1 and get(PICK)==get(APPROVED)==0
    t.put(IDENTIFIER,struct.pack('<I',6)+b'ticket')
    put(HIGH,LONG_END-LONG-5)
    assert t.run('share')==-1 and get(PICK)==get(APPROVED)==0
    put(HIGH,0)
    for error in [1,0]:
        assert t.run('share')==0 and get(PICK)>=LONG
        for i,(name,b) in enumerate(items):
            put(NEXT_V,i+1)
            for k in range(0,len(b),137):
                block=b[k:k+137]
                put(SLICE_W,len(block))
                t.put(BLOCK,block)
                t.run('capture')
                assert get(APPROVED)==0
        put(FIRST+24,error)
        t.run('publish')
        assert get(PICK)==0
        if error:assert get(APPROVED)==0
    ref=get(APPROVED)
    assert ref and get(ref)==4
    for i,(name,b) in enumerate(items):
        row=get(ref+4+4*i)
        assert data(row)==b and data(row+4)==name and data(row+8)==b'application/octet-stream'
    print('PASS four FileList entries, filenames, MIME and byte-exact independent slices')
    print('PASS missing ID, quota exhaustion, incomplete delivery and failed job leave list unpublished')
if __name__=='__main__':
    if not __debug__:raise SystemExit('enable assertions')
    verify()
