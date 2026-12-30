"""External disposable PZFS v1 media and independent snapshot oracle.

No native filesystem implementation is imported. Regular files/bytes only.
"""
from pathlib import Path
import hashlib
import struct
import sys

N=4096
S=512
SIZE=N*S
SLOT_LBAS=(16,32)
BODY_BYTES=5*S
RECORD_BYTES=256
RECORDS=8
MASK=(1<<64)-1
FNV_OFFSET=0xcbf29ce484222325
FNV_PRIME=0x100000001b3
VOLUME_MAGIC=b'PZFSV001'
BODY_MAGIC=b'PZFSB001'
COMMIT_MAGIC=b'PZFSC001'
DIR=1
FILE=2


def fnv64(data):
    x=FNV_OFFSET
    for byte in data:
        x=((x^byte)*FNV_PRIME)&MASK
    return x


def sector_zero():
    return VOLUME_MAGIC+struct.pack('<3Q',N,S,0x3153465a50)+bytes(S-32)


def make():
    return sector_zero()+bytes(SIZE-S)


def require(condition,why):
    if not condition:raise ValueError(why)


def sector(raw,lba):
    require(0<=lba<N and len(raw)==SIZE,'disk extent')
    return raw[lba*S:(lba+1)*S]


def parse_body(body):
    require(len(body)==BODY_BYTES,'body extent')
    magic,gen,count,root=struct.unpack_from('<8s3Q',body)
    require(magic==BODY_MAGIC and gen>0 and root==1 and 1<=count<=RECORDS,'body header')
    require(not any(body[32:S]),'body header padding')
    records=[]
    names=set()
    for i in range(RECORDS):
        record_id=i+1
        start=S+i*RECORD_BYTES
        raw=body[start:start+RECORD_BYTES]
        kind,parent,nlen,dlen=struct.unpack_from('<4Q',raw)
        if kind==0:
            require(not any(raw),'nonzero free record')
            records.append(None)
            continue
        require(kind in (DIR,FILE),'record type')
        require(nlen<=32 and dlen<=192,'record length')
        name=bytes(raw[32:32+nlen])
        payload=bytes(raw[64:64+dlen])
        require(not any(raw[32+nlen:64]) and not any(raw[64+dlen:]),'record padding')
        if record_id==1:
            require(kind==DIR and parent==nlen==dlen==0,'root record')
        else:
            require(1<=parent<record_id,'parent order')
            pr=records[parent-1]
            require(pr is not None and pr['type']==DIR,'parent directory')
            require(nlen>0 and b'\x00' not in name and b'/' not in name and name not in (b'.',b'..'),'record name')
            key=(parent,name)
            require(key not in names,'duplicate sibling name')
            names.add(key)
        require(kind!=DIR or dlen==0,'directory payload')
        records.append({'id':record_id,'type':kind,'parent':parent,'name':name,'data':payload})
    require(records[0] is not None and records[0]['type']==DIR,'missing root')
    require(sum(r is not None for r in records)==count,'record count')
    return {'generation':gen,'count':count,'root':root,'records':records}


def parse_slot(raw,slot):
    require(len(raw)==SIZE and slot in (0,1),'slot extent')
    lba=SLOT_LBAS[slot]
    commit=raw[lba*S:(lba+1)*S]
    body=raw[(lba+1)*S:(lba+6)*S]
    if not any(commit) and not any(body):
        return {'slot':slot,'status':'blank','generation':None,'records':None}
    try:
        magic,gen,digest,igen,ihash,which,version,checksum=struct.unpack_from('<8s7Q',commit)
        require(magic==COMMIT_MAGIC and gen>0 and version==1,'commit header')
        require(which==slot and (gen-1)&1==slot,'slot parity')
        require(igen==(gen^MASK) and ihash==(digest^MASK),'commit complements')
        require(checksum==fnv64(commit[:56]),'commit checksum')
        require(not any(commit[64:]),'commit padding')
        require(digest==fnv64(body),'body checksum')
        result=parse_body(body)
        require(result['generation']==gen,'generation mismatch')
        return {'slot':slot,'status':'valid','hash':digest,**result}
    except (ValueError,struct.error) as exc:
        return {'slot':slot,'status':'dirty_invalid','generation':None,'records':None,'reason':str(exc)}


def reserved_clean(raw):
    require(len(raw)==SIZE,'disk extent')
    # Everything outside sector zero and the two 6-sector slots must stay
    # exactly equal to the original blank fixture in this admitted profile.
    return not any(raw[S:16*S]) and not any(raw[22*S:32*S]) and not any(raw[38*S:])


def parse_volume(raw):
    require(len(raw)==SIZE,'disk extent')
    slots=[parse_slot(raw,i) for i in (0,1)]
    header_valid=raw[:S]==sector_zero()
    valid=[x for x in slots if x['status']=='valid']
    selected=max(valid,key=lambda x:x['generation']) if valid and header_valid else None
    if not header_valid:state='invalid'
    elif selected is not None:state='valid'
    elif all(x['status']=='blank' for x in slots):state='blank'
    else:state='invalid'
    return {'state':state,'header_valid':header_valid,'reserved_clean':reserved_clean(raw),
            'selected':selected,'slots':slots}


def encode_body(generation,records=None):
    # External test-fixture construction; records are ID-ordered
    # (type,parent,name bytes,data bytes), or None for free.
    if records is None:records=[(DIR,0,b'',b'')]
    records=list(records)
    require(0<generation<=MASK and len(records)<=RECORDS,'body input')
    records+= [None]*(RECORDS-len(records))
    out=bytearray(BODY_BYTES)
    struct.pack_into('<8s3Q',out,0,BODY_MAGIC,generation,sum(x is not None for x in records),1)
    for i,record in enumerate(records):
        if record is None:continue
        kind,parent,name,payload=record
        require(isinstance(name,bytes) and isinstance(payload,bytes) and len(name)<=32 and len(payload)<=192,'record input')
        at=S+i*RECORD_BYTES
        struct.pack_into('<4Q',out,at,kind,parent,len(name),len(payload))
        out[at+32:at+32+len(name)]=name
        out[at+64:at+64+len(payload)]=payload
    parse_body(out)
    return bytes(out)


def encode_commit(generation,slot,body):
    # Body may intentionally be malformed to enable tests against valid
    # checksums enclosing invalid record structure.
    require(0<generation<=MASK and slot in (0,1) and len(body)==BODY_BYTES,'commit input')
    digest=fnv64(body)
    first=struct.pack('<8s6Q',COMMIT_MAGIC,generation,digest,generation^MASK,digest^MASK,slot,1)
    return first+struct.pack('<Q',fnv64(first))+bytes(S-64)


def put_snapshot(raw,slot,generation,records=None,body=None):
    require(len(raw)==SIZE and slot in (0,1),'disk input')
    if body is None:body=encode_body(generation,records)
    require(len(body)==BODY_BYTES,'body input')
    out=bytearray(raw)
    lba=SLOT_LBAS[slot]
    out[lba*S:(lba+1)*S]=encode_commit(generation,slot,body)
    out[(lba+1)*S:(lba+6)*S]=body
    return bytes(out)


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('Usage: fixture.py NEW_FILE')
    data=make()
    with Path(sys.argv[1]).open('xb') as f:f.write(data)
    print(len(data),hashlib.sha256(data).hexdigest())
