"""Actual host x86-64 execution against independent namespace reference.
No compiler, assembler or simulated native result. Python only external oracle.
"""
import ctypes as C,mmap,random,struct,sys,time,statistics
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes
import namespace
F=0x19c000;ACTIVE=0x19d000;WORK=0x19e000;REQ=0x1a0000
MASK=(1<<64)-1
BODY=2560
OPS=('create','write','rename','remove','lookup','read','stat','list')
MUT=set(OPS[:4])

def encode(records,gen):
    b=bytearray(BODY)
    struct.pack_into('<8s3Q',b,0,b'PZFSB001',gen,len(records),1)
    for i,(kind,parent,name,data) in records.items():
        off=512+256*(i-1)
        struct.pack_into('<4Q',b,off,kind,parent,len(name),len(data))
        b[off+32:off+32+len(name)]=name
        b[off+64:off+64+len(data)]=data
    return bytes(b)

def name_ok(name,length):
    return 1<=length<=32 and len(name)==length and b'\0' not in name and b'/' not in name and name not in (b'.',b'..')

def valid(b):
    if len(b)!=BODY:return False
    magic,gen,count,root=struct.unpack_from('<8s3Q',b)
    if magic!=b'PZFSB001' or gen==0 or root!=1 or any(b[32:512]):return False
    seen={};siblings=set()
    for i in range(1,9):
        row=b[512+256*(i-1):512+256*i]
        kind,parent,n,d=struct.unpack_from('<4Q',row)
        if i==1:
            if row!=struct.pack('<Q',1)+bytes(248):return False
            seen[i]=1;continue
        if kind==0:
            if any(row):return False
            continue
        if kind not in (1,2) or not 1<=parent<i or seen.get(parent)!=1:return False
        if n>32 or d>192 or kind==1 and d:return False
        key=(parent,bytes(row[32:32+n]))
        if not name_ok(key[1],n) or key in siblings:return False
        if any(row[32+n:64]) or any(row[64+d:]):return False
        siblings.add(key);seen[i]=kind
    return count==len(seen)

class Native:
    def __init__(self):
        a=Bytes();namespace.emit(a)
        # Direct machine-code external ABI adapter. Verify all six
        # nonvolatile GPRs under distinct sentinels on every call.
        a.l('adapter')
        a.h('53 55 4154 4155 4156 4157 4883ec18')
        a.h('4989ff 4889f0 4889d3 48891c24 4c897c2408')
        sent=[0x11ac987654321001+i for i in range(4)]
        for op,n in zip(('48bd','49bc','49bd','49be'),sent):
            a.h(op+struct.pack('<Q',n).hex())
        a.h('41ffd0 483b1c24');a.r('0f85','abi_bad')
        a.h('4c3b7c2408');a.r('0f85','abi_bad')
        for cmp,n in zip(('4839d5','4939d4','4939d5','4939d6'),sent):
            a.h('48ba'+struct.pack('<Q',n).hex()+cmp);a.r('0f85','abi_bad')
        a.r('e9','abi_done')
        a.l('abi_bad');a.h('48b8'+struct.pack('<Q',0x7fffffffffffffff).hex())
        a.l('abi_done');a.h('4883c418 415f 415e 415d 415c 5d 5b c3')
        code=a.finish()
        self.code=mmap.mmap(-1,len(code),prot=mmap.PROT_READ|mmap.PROT_WRITE)
        self.code.write(code)
        self.base=C.addressof(C.c_char.from_buffer(self.code))
        libc=C.CDLL(None,use_errno=True)
        libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
        assert libc.mprotect(self.base,len(code),mmap.PROT_READ|mmap.PROT_EXEC)==0
        self.fn=C.CFUNCTYPE(C.c_int64,*([C.c_uint64]*5))(self.base+a.labels['adapter']-0x1000)
        self.labels=a.labels
        self.mem=C.create_string_buffer(REQ+4096);self.p=C.addressof(self.mem)
        self.calls=0
    def put(self,off,b):C.memmove(self.p+off,bytes(b),len(b))
    def get(self,off,n):return C.string_at(self.p+off,n)
    def word(self,off,v):self.put(off,struct.pack('<Q',v&MASK))
    def call(self,op,a=0,b=0,c=0):
        self.calls+=1
        result=self.fn(self.p,a&MASK,b&MASK,c&MASK,self.base+self.labels['fs_'+op]-0x1000)
        assert result!=0x7fffffffffffffff,'callee-saved ABI corrupted'
        return result
    def validate(self,b):
        self.put(WORK,b);before=self.get(WORK,4096)
        r=self.call('validate',self.p+WORK)
        assert self.get(WORK,4096)==before
        return r==0

def model(records,op,a,b,c,req,tx,mounted):
    if not mounted:return -13,None
    if tx not in (0,1):return -22,None
    if op in MUT and not tx:return -13,None
    name=req[:min(c,32)] if 0<=c<=32 else b''
    def parent():return b in records and records[b][0]==1
    def iderr():return -22 if not 1<=a<=8 else -2 if a not in records else 0
    def find(exclude=0):
        return next((i for i,r in records.items() if i!=exclude and r[1]==b and r[2]==name),0)
    if op=='create':
        if a not in (1,2):return -22,None
        if not parent():return -20,None
        if not name_ok(name,c):return -22,None
        if find():return -17,None
        i=next((i for i in range(b+1,9) if i not in records),0)
        if not i:return -28,None
        records[i]=(a,b,name,b'');return i,None
    if op=='lookup':
        if not parent():return -20,None
        if not name_ok(name,c):return -22,None
        return find() or -2,None
    if op=='list':
        if not parent():return -20,None
        if not 0<=a<=8:return -22,None
        return min((i for i,r in records.items() if i>a and r[1]==b),default=0),None
    err=iderr()
    if err:return err,None
    kind,parent_,oldname,data=records[a]
    if op in ('read','write'):
        if kind!=2:return -21,None
        if op=='read':return len(data),data.ljust(256,b'\0')
        if not 0<=c<=192:return -22,None
        records[a]=(kind,parent_,oldname,req[32:32+c]);return 0,None
    if op=='stat':
        row=struct.pack('<4Q',kind,parent_,len(oldname),len(data))+oldname.ljust(32,b'\0')+data.ljust(192,b'\0')
        return 0,row
    if a==1:return -22,None
    if op=='remove':
        if any(r[1]==a for r in records.values()):return -39,None
        del records[a];return 0,None
    assert op=='rename'
    if not parent() or b>=a:return -20,None
    if not name_ok(name,c):return -22,None
    if find(a):return -17,None
    records[a]=(kind,b,name,data);return 0,None

def main():
    native=Native();rng=random.Random(0x505a4831)
    root={1:(1,0,b'',b'')}
    sample={1:root[1],2:(1,1,b'docs',b''),3:(2,2,b'full',bytes(range(192))),
            4:(2,1,b'n'*32,b'x'),7:(1,2,b'sub',b''),8:(2,7,b'leaf',b'')}
    good=encode(sample,37)
    assert native.validate(good) and valid(good)
    # Every byte position toggled independently, plus deterministic mixed
    # corruptions. Some payload/name/generation changes remain valid;
    # reference parser, not an assumed failure, determines verdict.
    corruptions=0
    for offset in range(BODY):
        b=bytearray(good);b[offset]^=1
        assert native.validate(b)==valid(b),(offset,b)
        corruptions+=1
    for _ in range(3000):
        b=bytearray(good)
        for _ in range(rng.randint(1,8)):b[rng.randrange(BODY)]=rng.randrange(256)
        assert native.validate(b)==valid(b)
        corruptions+=1
    print(f'PASS {corruptions} independently parsed single/multi-byte corruption cases; native validator never writes body')
    active={1:root[1],2:(2,1,b'readonly',b'base')}
    work=dict(root)
    native.put(ACTIVE,encode(active,1)+bytes([0xa5])*(4096-BODY))
    native.put(WORK,encode(work,2)+bytes([0x5a])*(4096-BODY))
    results={}
    def step(op,a,b,c,req,tx=1,mounted=1):
        native.word(F+8,mounted);native.word(F+48,tx)
        native.put(REQ,req)
        records=work if tx else active
        expected,out=model(records,op,a,b,c,req,tx,mounted)
        actual=native.call(op,a,b,c)
        assert actual==expected,(op,a,b,c,expected,actual,records,req[:32])
        assert native.get(ACTIVE,4096)==encode(active,1)+bytes([0xa5])*(4096-BODY)
        assert native.get(WORK,4096)==encode(work,2)+bytes([0x5a])*(4096-BODY)
        if out is not None:
            req=req[:256]+out+req[512:]
        assert native.get(REQ,4096)==req,(op,a,b,c,actual)
        results[(op,actual if actual<0 else 0)]=results.get((op,actual if actual<0 else 0),0)+1
    def request(name=b'',data=b''):
        req=bytearray(rng.randbytes(4096));req[:len(name)]=name;req[32:32+len(data)]=data
        return bytes(req)
    # Explicit capacity, maximum name + data, duplicates, lower-id parent
    # restriction, moving and deleting, both active/work read selection.
    for i in range(2,9):step('create',2,1,len(f'n{i}'),request(f'n{i}'.encode()))
    step('create',2,1,5,request(b'extra'))
    step('create',2,1,2,request(b'n2'))
    step('write',2,0,192,request(data=bytes(range(192))))
    step('read',2,0,0,request())
    step('rename',8,1,32,request(b'X'*32))
    step('lookup',0,1,32,request(b'X'*32))
    for i in range(2,9):step('remove',i,0,0,request())
    step('create',1,1,1,request(b'd'))
    step('create',2,2,1,request(b'f'))
    step('remove',2,0,0,request())
    step('rename',2,3,1,request(b'x'))
    step('read',2,0,0,request())
    step('read',2,0,0,request(),tx=0)
    step('create',1,1,1,request(b'a'),tx=0)
    for _ in range(12000):
        op=rng.choice(OPS);tx=rng.choices([0,1,2],[2,15,1])[0];mounted=int(rng.randrange(20)!=0)
        selected=work if tx else active
        names=[r[2] for r in selected.values() if r[2]]
        name=rng.choice(names+[b'a',b'b',b'c',b'.',b'..',b'a/b',b'\0',b'X'*32,rng.randbytes(rng.randrange(1,33))])
        a=rng.choice(list(selected)+[0,9,-1]) if rng.random()<0.8 else rng.randrange(1,9)
        b=rng.choice([1,1,1,2]+list(selected)+[0,9,-1])
        if op=='create':a=rng.choice([1,2,2,0,3,-1])
        if op=='list':a=rng.choice([0,1,2,3,8,9,-1])
        c=len(name) if op!='write' else rng.choice([0,1,191,192,193,-1,rng.randrange(193)])
        if op in ('create','rename','lookup') and rng.random()<.15:c=rng.choice([0,33,-1,2])
        step(op,a,b,c,request(name),tx,mounted)
    # Corrupt mounted work must reject before writes; read-only active is
    # unaffected. Preserve byte-for-byte work and external request output.
    bad=bytearray(encode(work,2));bad[32]=1
    native.put(WORK,bad);native.word(F+48,1);native.word(F+8,1)
    req=request(b'x');native.put(REQ,req)
    assert native.call('create',2,1,1)==-22 and native.get(WORK,BODY)==bad and native.get(REQ,4096)==req
    native.put(WORK,encode(sample,2))
    native.put(REQ,request(b'full'))
    samples=[]
    for _ in range(1000):
        t=time.perf_counter_ns();assert native.call('lookup',0,2,4)==3
        samples.append(time.perf_counter_ns()-t)
    for op in OPS:
        assert results.get((op,0),0)>0,(op,results)
    errors=sorted({v for (_,v) in results if v<0})
    assert errors==[-39,-28,-22,-21,-20,-17,-13,-2],errors
    print(f'PASS 12000 randomized + explicit namespace operations, exact body/output/transaction selection, all errors {errors}; native ABI nonvolatiles verified on {native.calls} calls')
    print(f'Host native lookup median {statistics.median(samples):.0f} ns (includes ctypes adapter + validation; not VM/disk latency)')

if __name__=='__main__':main()
