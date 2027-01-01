"""Independent host-side model. Never attached to the guest or used for repair."""
from lab43i import *
def digest(buf):return hashlib.sha256(buf).digest()

def partition(m,expected):
    def get(at,count=1):return bytes(expected[at*512:(at+count)*512])
    def put(at,buf):expected[at*512:at*512+len(buf)]=buf
    n=m.sectors
    table=bytearray(get(2,32))
    assert table==get(n-33,32) and not any(table[256:])
    struct.pack_into('<16s16sQQQ72s',table,256,bytes.fromhex('50465a49504f53448000000000004349'),
                     m.pair,112640,n-34,0,'PZFS User'.encode('utf-16le'))
    for sector,start in [(1,2),(n-1,n-33)]:
        head=bytearray(get(sector))
        assert head[:8]==b'EFI PART' and struct.unpack_from('<Q',head,72)[0]==start
        struct.pack_into('<I',head,88,zlib.crc32(table))
        head[16:20]=bytes(4)
        struct.pack_into('<I',head,16,zlib.crc32(head[:92]))
        put(start,table);put(sector,head)
    print('PARTITION',112640,n-34,zlib.crc32(table),flush=True)

class Model:
    def __init__(self,m):
        self.m=m
        self.a=bytearray(m.disk.read_bytes())
        self.b=bytearray((m.path/'replica.img').read_bytes())
        self.max=(m.sectors-33-112640-528)//8
        self.gen=0
        self.cap=16
        self.files={}
        self.nv=m.root
    def store(self,rel,data):
        for buf,base in [(self.a,112640),(self.b,8)]:
            pos=(base+rel)*512
            buf[pos:pos+len(data)]=data
    def check(self):
        m=self.m
        for path,expected in [(m.disk,self.a),(m.path/'replica.img',self.b)]:
            with path.open('rb') as f:
                for i in range(0,len(expected),1<<20):
                    block=f.read(1<<20)
                    assert block==expected[i:i+(1<<20)],(path.name,i)
                assert not f.read(1)
        assert user_nv(m)==self.nv
        assert sha((m.path/'spare.img').read_bytes())==m.spare and m.archive.read_bytes()==m.copy
        print('DISKS',self.gen,sha(self.a),sha(self.b),self.nv.hex(),flush=True)
    def change(self,op,name=b'',value=b'',other=b'',size=None):
        if op=='format':partition(self.m,self.a)
        elif op=='grow':self.cap=size
        elif op=='rename':self.files[other]=self.files.pop(name)
        elif op=='delete':del self.files[name]
        else:
            assert op in ('put','save-home')
            pages=max(1,(len(value)+4095)//4096)
            live={page for _,start,count,_ in self.files.values() for page in range(start,start+count)}
            start=next(i for i in range(self.cap-pages+1) if not live.intersection(range(i,i+pages)))
            used={row for row,*_ in self.files.values()}
            row=self.files[name][0] if name in self.files else next(i for i in range(1024) if i not in used)
            self.files[name]=(row,start,pages,value)
            self.store(528+8*start,value.ljust(pages*4096,b'\0'))
            print('ALLOC',self.gen+1,row,start,pages,len(value),sha(value),flush=True)
        self.gen+=1
        self.meta=bytearray(131584)
        used=sum(item[2] for item in self.files.values())
        struct.pack_into('<32s8sQII16sII',self.meta,0,self.nv,b'PZFSI001',self.gen,self.cap,used,self.m.pair,self.max,528)
        for key,(row,start,pages,v) in self.files.items():
            struct.pack_into('<IIII64s32s',self.meta,512+128*row,1,start,len(v),pages,key,digest(v.ljust(pages*4096,b'\0')))
        self.store(264*((self.gen-1)%2),self.meta)
        print('COMMIT',self.gen,self.cap,used,sha(self.meta),flush=True)
        self.nv=digest(self.nv+digest(self.meta))
    def execute(self,op,name=b'',value=b'',other=b'',size=None,deny=False,expect=None):
        counts=run(self.m,op,self.gen,name,value,other,size,deny=deny)
        if expect is not None:assert counts==expect,(counts,expect)
        if not deny:
            if op=='get':
                _,start,pages,data=self.files[name]
                out=(self.m.path/'mail.img').read_bytes()
                assert struct.unpack_from('<4I',out,4095*512)==(1,start,len(data),pages)
                assert not any(out[4095*512+16:4096*512])
                assert out[4096*512:]==data.ljust(1<<20,b'\0')
                print('CONTENT',len(data),sha(data),flush=True)
            elif op=='list':assert (self.m.path/'mail.img').read_bytes()[4096*512:4096*512+131584]==self.meta
            elif op not in ('scrub','restore-home'):self.change(op,name,value,other,size)
        self.check()
