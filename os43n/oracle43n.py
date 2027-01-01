"""External model of authenticated records. No file operation is submitted here."""
import hashlib,struct
H=lambda b:hashlib.sha256(b).digest()

def overlay(prefix,blocks):
    raw=bytearray(prefix)
    assert len(prefix)>0 and len(prefix)%4096==0
    for base,content in blocks.items():
        assert base>=len(prefix) and (base-len(prefix))%4032==0
        assert len(content)==4032
        raw.extend(struct.pack('<Q56x',base)+content)
    return bytes(raw)

class Directory:
    def __init__(self,pair,capacity,root,quota=16):
        self.gen=1
        self.nv=root
        self.cap=quota
        self.maximum=capacity
        self.pair=pair
        self.records={}
        self.version=b'PZFSI001'
    def plan(self,count,exclude=()):
        blocked=sorted([(v[1],v[1]+v[2]) for v in self.records.values()]+list(exclude))
        start=0
        for lo,hi in blocked:
            if start+count<=lo:break
            start=max(start,hi)
        assert start+count<=self.cap
        return start
    def put(self,row,name,size,raw,prefix=0,area=None):
        pages=len(raw)//4096
        assert pages*4096==len(raw) and pages
        if area is None:area=self.plan(pages)
        assert area+pages<=self.cap
        for _,pos,qty,*_ in self.records.values():
            assert area+pages<=pos or pos+qty<=area
        self.records[row]=(name,area,pages,size,prefix,H(raw))
        if prefix:self.version=b'PZFSL001'
        self.commit()
        return area
    def commit(self):
        self.gen+=1
        used=sum(v[2] for v in self.records.values())
        meta=bytearray(131584)
        struct.pack_into('<32s8sQII16sII',meta,0,self.nv,self.version,self.gen,self.cap,used,self.pair,self.maximum,528)
        for row,(name,area,pages,size,prefix,digest) in self.records.items():
            offset=512+128*row
            struct.pack_into('<4I64s32s',meta,offset,1+bool(prefix),area,size&0xffffffff,pages,name,digest)
            if prefix:struct.pack_into('<QI',meta,offset+112,size,prefix)
        self.meta=meta
        self.nv=H(self.nv+H(meta))
        self.receipt=f'{self.gen} {self.cap} {used} {H(meta).hex()}'
