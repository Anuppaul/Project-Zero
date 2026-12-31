"""Host-only, byte-for-byte reference for the v6 catalog and runtime page tables."""
from lab40 import *
import hashlib
def sha(data):return hashlib.sha256(data).digest()
class Oracle:
    def __init__(self,raw):
        self.raw=bytearray(raw)
        self.gen,cat=m.snapshot(raw)
        self.cat=bytearray(cat)
        self.writes=self.flush=0
    def digest(self):return sha(self.cat[16:48]+sha(self.cat))
    def row(self,i):return struct.unpack_from('<8I',self.cat,3072+32*i)
    def index(self,ident):return next((i for i in range(32) if self.row(i)[0]==ident),None)
    def offset(self,i):return (256+290*i+145*self.row(i)[5])*512
    def commit(self,change):
        c=self.cat
        c[16:48]=self.digest()
        self.gen+=1
        struct.pack_into('<Q',c,8,self.gen)
        if isinstance(change,tuple):
            action,i=change
            row=list(self.row(i))
            if action=='remove':
                row[2:5]=[0,0,2];row[6:]=[0,0]
                c[4096+i*32:4128+i*32]=bytes(32)
            else:
                assert action=='revoke'
                row[4]=3
            struct.pack_into('<8I',c,3072+32*i,*row)
        elif change[:8]==b'PZKEY004':
            c[512:3072]=change
        else:
            ident,rights,length,version,key,entry=struct.unpack_from('<6I',change,12)
            i=self.index(ident)
            if i is None:i=self.index(0);bank=0
            else:bank=1-self.row(i)[5]
            struct.pack_into('<8I',c,3072+32*i,ident,version,rights,key,1,bank,length,entry)
            c[64+i*12:76+i*12]=change[65800:65812]
            c[4096+i*32:4128+i*32]=sha(change)
            pos=self.offset(i)
            self.raw[pos:pos+74240]=change
            self.writes+=145;self.flush+=1
        seal=struct.pack('<8sQQ',b'PZSEAL06',self.gen,m.fnv(c))
        pos=(192+16*((self.gen-1)%2))*512
        self.raw[pos:pos+5632]=seal+struct.pack('<Q',m.fnv(seal))+bytes(480)+c
        self.writes+=12;self.flush+=3
    def check(self,g,p):
        observed=g.disk.read_bytes()
        assert observed==self.raw,('first differing disk byte',next((i,a,d) for i,(a,d) in enumerate(zip(observed,self.raw)) if a!=d))
        assert g.memory(p+CAT,5120)==self.cat
        assert g.memory(p+store.CURRENT,32)==self.digest()
        assert m.stats(g)==(self.writes*512,self.writes,self.flush,0),m.stats(g)
        assert b.q(g,p,REG+8)==1 and b.q(g,p,PENDING)==0
        policy=struct.unpack_from('<Q',self.cat,536)[0]
        for i in range(32):
            ident,ver,rights,key,state,*_=self.row(i)
            wanted=ident if state==1 and rights&8 and not (policy>>(key-1))&1 else 0
            assert g.memory(p+M+0x900+4*i,4)==struct.pack('<I',wanted),(i,wanted)
            assert g.memory(p+M+0xd80+4*i,4)==struct.pack('<I',ver)
        assert g.memory(p+M+0xc00,384)==self.cat[64:448]

def live(g,p,i,pkg,value):
    ident,rights,length,version,key,entry=struct.unpack_from('<6I',pkg,12)
    count=(length+4095)//4096
    leaves=m.arena(g,p)[i*32:i*32+32]
    assert {n for n,x in enumerate(leaves) if x}==set(range(8+count))
    pa=[x&0xfffff000 for x in leaves]
    assert b.q(g,p,0x374008+i*256)==pa[0]==b.row(g,p,i)[13]
    def page(n):return g.memory(pa[n],4096)
    nx=1<<63
    pt=bytearray(16384)
    for off,num in [(0,b.q(g,p,0x123000)&~32),(8,pa[1]|7),(4096,pa[2]|7),(8192,pa[3]|7),
                    (0x3008,pa[4]|nx|7),(0x3018,pa[5]|nx|7),(0x30a0,pa[6]|nx|5),(0x30a8,pa[7]|nx|7)]:
        struct.pack_into('<Q',pt,off,num)
    for n in range(count):struct.pack_into('<Q',pt,0x3020+8*n,pa[8+n]|5)
    actual=bytearray(b''.join(map(page,range(4))))
    for off in range(0,len(pt),8):
        val=struct.unpack_from('<Q',actual,off)[0]
        if val:struct.pack_into('<Q',actual,off,val&~(0x60 if off>=12288 else 0x20))
    assert pt==actual
    assert b''.join(page(8+n) for n in range(count))==pkg[256:256+length].ljust(count*4096,b'\xcc')
    assert page(6)==pkg[65792:69888] and page(7)==struct.pack('<I',value)+bytes(4092)
    user=page(4);gen=b.row(g,p,i)[0]
    assert struct.unpack_from('<Q8xQQ',user)==(gen,i,ident)
    assert struct.unpack_from('<Q',user,72)==(8,) and struct.unpack_from('<Q',user,120)==(1,)
    assert struct.unpack('<4Q',g.memory(p+b.C+64+i*32,32))==(1,rights,length,ident)
    assert b.cap(g,p,i)[0:3]==(i,i,gen) and b.cap(g,p,i)[4]==1
    assert b.q(g,p,pool(i))==ident and b.q(g,p,LIVE+i*256)==gen
    if ident==dist.THERM:
        assert user[0x528:0x52e]==b'%04d C'%value
        assert user[0x5a8:0x5ae]==b'%04d F'%(32+value*9//5)
    else:assert user[0x5a8:0x5ac]==b'%04d'%value
    print('PASS live slot',i,'generation',gen,'id',hex(ident),'v',version,'value',value,'RX/RO/RW, 8 denied management calls')
    return gen
