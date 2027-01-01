"""Check linked guest regions, VM receipts, TPM transitions and the retained scanouts."""
import sys,struct,statistics,math,ast,hashlib
from pathlib import Path
from functools import lru_cache
from PIL import Image
from oracle43u import Directory,overlay
import components43u as c
from verify43i import H,un,rows,single,roots
HERE=c.HERE
# sectors, ordinary boots, maintenance sequence, last audited generation, desktop mutations
CASES={'fleet':(131072,3,'format',194,''),
       'upgrade':(131072,3,'format',3,''),
       'fence':(131072,6,'format',3,''),
       'swap':(131072,3,'format',1,''),
       'tier':(131072,4,'format',10,''),
       'sixtyfour':(131072,3,'format',130,''),
       'restart':(131072,3,'format',5,''),
       'spare':(131072,2,'format put',2,''),
       'growth':(131072,3,'format',6,''),
       'enroll':(131072,3,'format',2,''),
       'guard':(131072,3,'format',1,''),
       'volume':(131072,2,'format',1,''),
       'combined':(131072,2,'format',1,''),
       'flow':(196613,2,'format',10,'grow '+'put '*6+'rename delete'),
       'latency':(458757,2,'format',5,'grow put put'),
       'background':(524293,2,'format',6,'grow put put put'),
       'cancel':(262144,2,'format put',6,'grow put put put'),
       'edges':(135169,1,'format put list',13,'delete '+'put '*7+'delete put rename'),
       'repair':(163847,9,'format put put get',4,'rename'),
       'power':(147457,8,'format put',3,''),
       'timeout':(147457,1,'format put',2,''),
       'drill':(196613,3,'format',1,''),
       'wide':(196613,2,'format',13,''),
       'parallel':(393221,2,'format',6,''),
       'queues':(135169,2,'format put put',3,''),
       'rebind':(327681,2,'format',11,'grow '+'put '*6+'delete put'),
       'recovery':(262144,3,'format',6,''),
       'copies':(327681,2,'format',12,''),
       'compat':(131072,2,'format put !list !put',3,''),
       'scale':(131072,3,'format',18,''),
       'mixed':(131072,3,'format',35,''),
       'wave':(491525,2,'format',18,''),
       'fragment':(131072,3,'format',28,''),
       'pool':(131072,3,'format',66,''),
       'readfault':(131072,2,'format put',2,''),
       'active':(131072,2,'format',5,''),
       'resume':(131072,3,'format',5,''),
       'failure':(131072,2,'format',3,''),
       'failover':(131072,2,'format',6,''),
       'owner':(131072,2,'format',1,''),
       'capacity':(131072,2,'format',5,''),
       'burst':(131072,3,'format',34,''),
       'extents':(131072,2,'format',125,''),
       'resync':(131072,3,'format put put',3,''),
       'replacement':(131072,3,'format',6,''),
       'demo':(524293,4,'format',1,'')}
@lru_cache(None)
def identity(n,eui,pair):
    img,l,size=c.build(n,eui,pair)
    volume,shell,_=c.inspect(img,l,size)
    assert shell==(HERE/'shell.bin').read_bytes()
    return l,f'{n} {len(img)} {len(volume)} {c.sha(volume)}',f"{l['desktop_code']} {size} {c.sha(shell)}"

@lru_cache(None)
def digests(prefix,size,last=b''):
    """Logical and page-padded digests of a zero-extended file, in bounded space."""
    h=hashlib.sha256(prefix)
    zeros=bytes(1<<20)
    blocks,left=divmod(size-len(prefix)-len(last),len(zeros))
    assert blocks>=0
    for _ in range(blocks):h.update(zeros)
    h.update(zeros[:left])
    h.update(last)
    logical=h.hexdigest()
    h.update(zeros[:max(4096,(size+4095)&~4095)-size])
    return logical,h.digest()

def large_records(case,log,chain,pair,maximum):
    # Recreate every directory byte for the two large-file experiments
    # independently of both the live model and the logged COMMIT digests.
    prefix,length=(b'test',134217729) if case=='latency' else (b'begin',100663419)
    records=[None,None,(0,b'',0,b''),(1,prefix,len(prefix),b''),(2,prefix,length,b'')]
    if case=='background':records.append((24579,prefix,length,b'\xa5'))
    allocations=[]
    commits=[]
    for gen,record in enumerate(records,1):
        quota=16 if gen==1 else maximum
        meta=bytearray(131584)
        pages=0
        if record:
            start,head,size,tail=record
            pages=max(1,(size+4095)//4096)
            logical,padded=digests(head,size,tail)
            allocations.append(f'{gen} 0 {start} {pages} {size} {logical}')
            struct.pack_into('<IIII64s32s',meta,512,1,start,size,pages,b'log',padded)
        struct.pack_into('<32s8sQII16sII',meta,0,chain[gen-1],b'PZFSI001',gen,quota,pages,pair,maximum,528)
        commits.append(f'{gen} {quota} {pages} {c.sha(meta)}')
        assert H(chain[gen-1]+H(meta))==chain[gen]
    assert rows(log,'COMMIT')==commits and rows(log,'ALLOC')==allocations
    assert len([r for r in rows(log,'DISKS') if r.startswith(f'{gen} ')])==3

@lru_cache(None)
def dual_roots(pair,maximum,start,recovery):
    a=Directory(pair,maximum,start,maximum)
    a.commit()
    expected=[a.nv]
    for i,name in enumerate([b'a',b'b']):
        a.put(i,name,0,bytes(4096))
        expected.append(a.nv)
    if recovery:
        pos=1<<32
        a.put(0,b'a',pos+1,bytes(4096),1,12290)
        expected.append(a.nv)
        idx=(pos-4096)%4032
        page=bytearray(4032);page[idx]=171
        a.put(0,b'a',pos+1,overlay(bytes(4096),{pos-idx:page}),1,12291)
    else:
        a.put(0,b'a',24<<20,bytes(24<<20),area=20482)
        expected.append(a.nv)
        a.put(1,b'b',80<<20,bytes(80<<20),area=2)
    return tuple(expected+[a.nv])

def check_fragment(log,chain,pair,capacity):
    # Reconstruct metadata from the intended actions, including gaps left
    # in the continuation table when an earlier file is deleted.
    live={}
    stamp=b'PZFSI001'
    def check(gen,owner,run,name,size=0,tail=False,base=0):
        nonlocal stamp
        if run:live[owner]=(run,name,size,tail,base)
        else:del live[owner]
        if len(run)>1:stamp=b'PZFSM001'
        meta=bytearray(131584)
        total=sum(len(e[0]) for e in live.values())
        struct.pack_into('<32s8sQII16sII',meta,0,chain[gen-1],stamp,gen,16,total,pair,capacity,528)
        pages=set()
        for index,(areas,filename,length,nonzero,ext) in live.items():
            assert not pages.intersection(areas)
            pages.update(areas)
            raw=bytearray(len(areas)*4096)
            if nonzero:raw[-1]=165
            off=512+index*128
            struct.pack_into('<4I64s32s',meta,off,1,areas[0],length,len(areas),filename,H(raw))
            if len(areas)>1:
                struct.pack_into('<I',meta,off+124,1)
                for k,p in enumerate(areas[1:],ext):struct.pack_into('<III',meta,80+12*k,index+1,p,1)
        assert H(chain[gen-1]+H(meta))==chain[gen]
        assert rows(log,'COMMIT')[gen-1]==f'{gen} 16 {total} {c.sha(meta)}'
    for i in range(15):check(i+2,i,[i],bytes([97+i]))
    for gen,i in enumerate(range(1,15,2),17):check(gen,i,[],b'')
    first=[1,3,5,7]
    second=[0,9,11,13]
    check(24,0,first,b'a',16384)
    check(25,0,second,b'a',16384,True)
    check(26,1,first,b'z',16384,True,3)
    check(27,0,[],b'')
    check(28,1,[0],b'z',3)
    def observation(gen,*files):
        return str(gen)+' '+str([(index,[(p,1) for p in parts]) for index,parts in files])
    both=observation(26,(0,second),(1,first))
    assert rows(log,'EXTENT')==[observation(24,(0,first)),observation(25,(0,second)),both,both,both,observation(27,(1,first)),observation(28)]
    assert single(log,'SCATTERCOLD')=='16384 16320 A5 '+chain[26].hex()
    assert single(log,'HEALED')=='57999359 16384 0'
    assert single(log,'RECLAIM')=='28 8 '+chain[28].hex() and 'No free record or extent' in log

@lru_cache(None)
def published(pair,capacity,first,wave,order,reuse):
    a=Directory(pair,capacity,first,capacity if wave else 16)
    history=[]
    def record():
        history.append((a.receipt,a.nv))
    if wave:a.commit();record()
    for i in range(8):
        a.put(i,bytes([97+i]),0,bytes(4096));record()
    sizes=[(32-3*i)*(1<<20)+i+1 for i in range(8)][::-1] if wave else list(range(1,9))
    for row in order:
        length=sizes[row]
        area=8+sum((n+4095)//4096 for n in sizes[row+1:]) if wave else 8+row
        a.put(row,bytes([97+row]),length,bytes((length+4095)&~4095),area=area);record()
    if not wave:a.put(reuse,bytes([97+reuse]),9,bytes(4096),area=0);record()
    return history

def concurrent(case,log,n,pair):
    # Intermediate simultaneous publications are real mirror slot captures.
    # Only compare whole-image receipts at the quiescent checkpoints.
    wave=case=='wave'
    base=10 if wave else 9
    receipts=rows(log,'DISKS')
    prefix='\n'.join(line for line in log.splitlines() if not line.startswith('DISKS 18 '))
    chain=roots(prefix,n,'resident')
    assert len(chain)==base+1
    pubs=rows(log,'PUBLISH')
    order=tuple(int(p.split()[1]) for p in pubs)
    assert sorted(order)==list(range(8))
    reuse=-1
    if not wave:
        index,area,old,new,digest,root=single(log,'REUSED').split()
        reuse=int(index)
        assert 0<=reuse<8 and area=='0' and (old,new)==('1','2')
        assert single(log,'LEGACY_POOL')=='4 0'
    history=published(pair,(n-33-112640-528)//8,chain[1],wave,order,reuse)
    for gen,(receipt,nv) in enumerate(history,2):
        if gen<=base:
            assert nv==chain[gen] and rows(log,'COMMIT')[gen-1]==receipt
        else:
            chain.append(nv)
            if not wave and gen==18:
                assert un(root)==nv and digest==receipt.split()[-1]
                continue
            tag,row,pos,dig,hashval=pubs[gen-base-1].split()
            assert int(tag)==gen and un(hashval)==nv and dig==receipt.split()[-1]
            i=7-int(row)
            start=8+sum((32-3*z)*256+1 for z in range(i)) if wave else 8+int(row)
            assert int(pos)==start
    last=[r for r in receipts if r.startswith('18 ')]
    assert len(last)==(4 if wave else 2) and len(set(last))==1
    _,a,b,root=last[0].split()
    assert un(a)!=un(b) and un(root)==chain[18]
    if wave:
        assert single(log,'SCREEN').startswith('eight 2 1 ')
        for i,row in enumerate(rows(log,'GROWING')):
            size=(32-3*i)*(1<<20)+i+1
            start=8+sum((32-3*z)*256+1 for z in range(i))
            assert list(map(int,row.split()))==[i+1,i+1,((2<<(i+1))-2 if i<7 else 255),start,size]
        assert len(rows(log,'GROWING'))==8
        samples=rows(log,'WAVE')
        assert len(samples)==3
        for i,row in enumerate(samples):
            data=list(map(float,row.split()))
            assert len(data)==11 and all(0<data[k]<(32-3*k)*256+1 for k in range(8))
            assert all(math.isfinite(v) and v>0 for v in data)
            if i:assert all(x<y for x,y in zip(old,data))
            old=data
        peak,empty,issued,retired,overlap,elapsed=single(log,'RETIRED').split()
        assert peak=='8' and empty=='0' and issued==retired and int(issued)>=8
        assert int(overlap)>=old[8] and old[10]<float(elapsed)<math.inf
        assert rows(log,'COLDROW')==[f'{i} {((11+3*i)<<20)+8-i}' for i in range(8)]
    else:
        leased=rows(log,'LEASE')
        assert len(leased)==7
        for i,line in enumerate(leased,1):
            mask=(2<<i)-2
            vals=list(map(int,line.split()))
            assert vals[:5]==[i,i,i,mask,mask] and vals[5]<512
        pending=rows(log,'PENDING')
        assert len(pending)==8
        for i,line in enumerate(pending):
            qid,op,ns,lba,dma,head,tail,cid,phase,observed=map(int,line.split())
            assert (qid,op,ns,lba,dma)==(i+1,1,1,536+8*(8+(i-1)%8),c.j.buffer(i))
            assert 0<=head<16 and tail==(head+1)%16 and cid>0 and phase in (0,1) and phase==1-observed
        fields=list(map(int,single(log,'SATURATED').split()))
        assert fields[:5]==[255,255,255,8,1] and fields[6]>fields[5]
        peak,empty,created,released=map(int,single(log,'DRAIN').split())
        assert (peak,empty)==(8,0) and created==released>=8
    return chain

def check_mixed(log,n,pair):
    # Only generation 30 and 35 are quiescent during the gated session.
    prefix='\n'.join(line for line in log.splitlines() if not line.startswith(
        tuple(f'{t} {g} ' for t in ('COMMIT','DISKS') for g in range(31,36))))
    chain=roots(prefix,n,'resident')
    assert len(chain)==31
    assert single(log,'ASYMMETRIC')=='5 5 31 1'
    plans=rows(log,'PLANNED')
    pending=rows(log,'PENDING')
    assert len(plans)==len(pending)==5
    for j in range(5):
        slot=(j+1)%5
        assert list(map(int,plans[j].split()))==[j,slot,[2,6,14,30,31][j],4*j+1,1,4*j+3,1]
        qid,op,ns,lba,dma,head,tail,cid,phase,cq=map(int,pending[j].split())
        assert (qid,op,ns,lba,dma)==(slot+1,1,1,536+8*(4*j+1),c.j.buffer(slot))
        assert 0<=head<16 and tail==(head+1)%16 and cid>0 and phase in (0,1) and phase==1-cq
    commits=rows(log,'COMMIT')
    assert len(commits)==35
    current={}
    def checkpoint(gen,order=()):
        used=len(current)+len(order)
        data=bytearray(131584)
        struct.pack_into('<32s8sQII16sII',data,0,chain[gen-1],b'PZFSM001' if order else b'PZFSI001',
                         gen,20,used,pair,(n-33-112640-528)//8,528)
        for i in current:
            offset=512+128*i
            split=i in order
            struct.pack_into('<IIII64s32s',data,offset,1,i*2+1 if split else i,4097+i//2 if split else 0,
                             1+split,bytes([97+i]),H(bytes(8192 if split else 4096)))
            if split:
                struct.pack_into('<I',data,offset+124,1)
                struct.pack_into('<III',data,80+order.index(i)*12,i+1,i*2+3,1)
        assert commits[gen-1]==f'{gen} 20 {used} {c.sha(data)}'
        root=H(chain[gen-1]+H(data))
        if gen==len(chain):chain.append(root)
        assert root==chain[gen]
        return c.sha(data),root.hex()
    checkpoint(2)
    for i in range(19):
        current[i]=True
        checkpoint(3+i)
    for g,i in enumerate(range(1,19,2),22):
        del current[i]
        checkpoint(g)
    order=[]
    for gen,receipt in enumerate(rows(log,'MIXED'),31):
        tag,job,digest,root=receipt.split()
        order.append(2*int(job))
        assert int(tag)==gen and checkpoint(gen,order)==(digest,root)
    assert sorted(order)==[0,2,4,6,8]
    last=[r for r in rows(log,'DISKS') if r.startswith('35 ')]
    assert len(last)==4 and len(set(last))==1
    _,primary,mirror,root=last[0].split()
    assert un(primary)!=un(mirror) and un(root)==chain[-1]
    assert rows(log,'MIXEDCOLD')==[f'{i} {4097+i} 4096' for i in range(5)]
    return chain

def burst(log,n,pair,width):
    end=2*width+2
    names=[f'{i:02d}'.encode() for i in range(width)] if width>=64 else [bytes([v]) for v in b'abcdefghijklmnopqrstuvwxyz012345'[:width]]
    prefix='\n'.join(s for s in log.splitlines() if not s.startswith(f'DISKS {end} '))
    chain=roots(prefix,n,'resident')
    commits=rows(log,'COMMIT')
    assert len(chain)==width+3
    a=Directory(pair,(n-33-112640-528)//8,chain[1],2*width)
    a.commit()
    assert a.receipt==commits[1] and a.nv==chain[2]
    for i in range(width):
        a.put(i,names[i],0,bytes(4096),area=i)
        assert a.receipt==commits[i+2] and a.nv==chain[i+3]
    leased=rows(log,'LEASE')
    assert len(leased)==width-1
    for i,line in enumerate(leased,1):
        mask=(2<<i)-2
        vals=list(map(int,line.split()))
        assert vals[:5]==[i,i,i,mask,mask] and 0<=vals[5]<(16384 if width>64 else 8192 if width>=64 else 2048)
    pending=rows(log,'PENDING')
    assert len(pending)==width
    for i,line in enumerate(pending):
        qid,op,ns,lba,dma,head,tail,cid,phase,observed=map(int,line.split())
        assert (qid,op,ns,lba,dma)==(i+1,1,1,536+8*(width+(i-1)%width),c.j.buffer(i))
        assert 0<=head<16 and tail==(head+1)%16 and cid>0 and phase in (0,1) and phase==1-observed
    fields=list(map(int,single(log,'SATURATED').split()))
    assert fields[:5]==[(1<<width)-1]*3+[width,1] and fields[6]>fields[5]
    peak,empty,created,released=map(int,single(log,'DRAIN').split())
    # Mount, list navigation and the writes consume leases. A completion
    # can request another list refresh. Only commits advance generation.
    assert (peak,empty)==(width,0) and created==released>=2*width
    if width>=64:
        assert rows(log,'SELECTED_ROW')==[f'{i} {min(i,5)} {i:02d} {i+1}' for i in range(width)]
    pubs=rows(log,'PUBLISH')
    assert sorted(int(r.split()[1]) for r in pubs)==list(range(width))
    for gen,line in enumerate(pubs,width+3):
        i=int(line.split()[1])
        a.put(i,names[i],i+1,bytes(4096),area=width+i)
        assert line==f'{gen} {i} {width+i} {H(a.meta).hex()} {a.nv.hex()}'
        chain.append(a.nv)
    final=[r for r in rows(log,'DISKS') if r.startswith(f'{end} ')]
    assert len(final)==3 and len(set(final))==1
    _,p,r,root=final[0].split()
    assert un(p)!=un(r) and un(root)==chain[-1]
    # The shared UI logger records 28 draft bytes. The live burst suite
    # also compares the unabridged result returned by the guest.
    reads=[s for s in rows(log,'FILES') if s.startswith('ret 14 ')]
    assert len(reads)==width
    for i,line in enumerate(reads,1):
        fields=(end,i-1,min(i,64),0,0,0,0,i,0)
        assert line==f"ret 14 {fields} b'Verified / Enter saves window' b'{'00'*min(i,14)}'"
    return chain

def extents(log,n,pair):
    prefix='\n'.join(s for s in log.splitlines() if not s.startswith(('COMMIT ','DISKS ')) or int(s.split()[1])<=2)
    chain=roots(prefix,n,'resident')
    assert len(chain)==3
    commits=rows(log,'COMMIT')
    assert len(commits)==125
    a=Directory(pair,(n-33-112640-528)//8,chain[1],82)
    a.commit()
    assert a.receipt==commits[1] and a.nv==chain[2]
    def confirm():
        assert a.gen==len(chain) and a.receipt==commits[a.gen-1]
        chain.append(a.nv)
    for i in range(81):
        a.put(i,f'f{i}'.encode(),0,bytes(4096),area=i)
        confirm()
    for row in range(1,81,2):
        del a.records[row]
        a.commit()
        confirm()
    assert rows(log,'MAP')==[f'{i} {chain[i].hex()}' for i in range(3,124)]
    # Rebuild generation 124 directly from the preceding bytes. Check
    # that the 40 continuation runs occupy exactly four descending rows.
    meta=a.meta
    struct.pack_into('<32s8sQII',meta,0,chain[-1],b'PZFSN001',124,82,81)
    struct.pack_into('<4I64s32s12xI',meta,512,1,1,167936,41,b'f0',H(bytes(167936)),1)
    for i,page in enumerate(range(3,82,2)):
        row,idx=divmod(i,13)
        pos=len(meta)-128*(row+1)
        if not idx:struct.pack_into('<III4xB',meta,pos,3,1,min(13,40-i),64)
        struct.pack_into('<II',meta,pos+24+8*idx,page,1)
    assert commits[123]=='124 82 81 '+H(meta).hex()
    chain.append(H(chain[-1]+H(meta)))
    assert single(log,'EXTENDED')=='124 41 13 13 13 1 '+chain[124].hex()
    assert single(log,'LAST_RUN')==f'{(112640+528)*512+82*4096-1} 167936 0'
    a.nv=chain[-1]
    a.gen=124
    a.version=b'PZFSN001'
    del a.records[0]
    a.put(0,b'f0',1,bytes(4096),area=0)
    confirm()
    assert single(log,'RELEASED')=='125 4 '+chain[-1].hex()
    seen={}
    for line in rows(log,'DISKS'):
        gen,p,r,root=line.split()
        assert un(root)==chain[int(gen)] and un(p)!=un(r)
        assert seen.setdefault(gen,line)==line
    assert [int(r.split()[0]) for r in rows(log,'DISKS')]==[1,2,83,123,124,124,124,125,125]
    return chain

def replacement(log,n,pair,chain):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    for i,data in enumerate((b'',b'hi',b'hix',b'hixy',b'hixyz'),2):
        a.put(0,b'a',len(data),data.ljust(4096,b'\0'))
        assert a.receipt==rows(log,'COMMIT')[i-1] and chain[i]==a.nv
    disks={int(r.split()[0]):r.split() for r in rows(log,'DISKS')}
    assert single(log,'DEGRADED').split()==['4',disks[4][1],disks[3][2],chain[4].hex()]
    assert single(log,'RESTORED')=='1 1 '+chain[4].hex()
    assert single(log,'STALE').split()==['6',disks[5][2],chain[6].hex()]
    assert single(log,'REPAIRED')==f'{(112640+528)*512+4} 4096 0 '+chain[6].hex()
    blank=bytes((n-33-112640+8)*512)
    assert rows(log,'REJECT')==[f'{tag} {H(raw).hex()} {chain[4].hex()}' for tag,raw in
                                [('foreign',blank),('occupied',blank[:-1]+b'X')]]
    assert [s.split()[0] for s in rows(log,'SCREEN')]==['degraded','rebuilt']
    events=rows(log,'BAY')
    assert len(events)==12
    bar=int(events[0].split()[2])
    assert bar>=1<<31 and bar%16384==0
    original=f'original copyctl {bar} 3 16 3'
    eject='eject empty 0 1 16 1'
    expected=[original,eject]
    for name in ('foreign','occupied','newctl'):
        expected.append(f'insert {name} -1 1 16 1')
        if name=='newctl':expected.append(f'rebuilt newctl {bar} 3 12 3')
        expected.append(eject)
    # Firmware may assign a different BAR after a cold boot.
    for line,where,mask in zip(events[-3:],('stale','recovered','cold'),(1,3,3)):
        addr=int(line.split()[2])
        assert addr>=1<<31 and addr%16384==0
        expected.append(f'{where} copyctl {addr} {mask} 12 {mask}')
    assert [s.rsplit(' ',1)[0] for s in events]==expected
    pids=[int(s.split()[-1]) for s in events]
    assert min(pids)>0 and len(set(pids[:9]))==1 and pids[9]==pids[10]
    assert log.count("b'Mirror rejected / degraded'")==2
    assert log.count("b'Mirror rebuilt / verified'")==2
    assert "b'Replica read / K to repair' b'hixyz'" in log

def resync(log,n,pair,chain,where):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    for index,(name,word) in enumerate(((b'one',b'alpha'),(b'two',b'bravo'))):
        a.put(index,name,5,word.ljust(4096,b'\0'))
        assert a.nv==chain[index+2] and a.receipt==rows(log,'COMMIT')[index+1]
    # Reproduce every sector of the spare immediately after the abrupt
    # stop and after the retried join. No old slot, free data or log bytes.
    spare=bytearray((n-33-112640+8)*512)
    spare[:40]=b'PZCOPY4I'+un(single(log,'VOLUME').split()[0])
    start=(8+528)*512
    spare[start:start+5]=b'alpha'
    assert single(log,'INTERRUPTED_JOIN')==f'{where} {H(spare).hex()} {a.nv.hex()}'
    spare[start+4096:start+4101]=b'bravo'
    spare[4096:4096+131584]=a.meta
    assert single(log,'REJOINED')==f'{H(spare).hex()} {a.nv.hex()}'
    events=[s.split() for s in rows(log,'BAY')]
    assert [e[0] for e in events]==['eject','insert','partial','resumed','cold']
    assert [e[1] for e in events]==['empty','newctl','copyctl','copyctl','copyctl']
    assert [e[3:6] for e in events]==[['1','16','1']]*2+[['1','12','1']]+[['3','12','3']]*2
    assert events[0][-1]==events[1][-1] and events[2][-1]==events[3][-1]
    assert log.count("b'Verified / Enter saves window' b'bravo'")==2
    assert "b'Verified / Enter saves window' b'alpha'" in log
    assert "b'Verified / copies synchronized'" in log

def primary_audit(case,log,n,pair,chain):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    commits=rows(log,'COMMIT')
    def put(data,area,quota=16,size=None,prefix=0):
        a.cap=quota
        a.put(0,b'a',len(data) if size is None else size,data.ljust(4096,b'\0'),prefix,area=area)
        assert a.nv==chain[a.gen] and a.receipt==commits[a.gen-1]
    put(b'',0)
    if case=='capacity':
        put(bytes((a.maximum-1)*4096),1,a.maximum)
        put(bytes(1),0)
        put(bytes(4096),1,size=1<<32,prefix=1)
        spec=[('fixed',2,16),('full',3,a.maximum),('refused',3,a.maximum),
              ('released',4,16),('sparse',5,16),('cold',5,16)]
        assert rows(log,'CAPACITY')==[f'{name} {g} {quota} {a.maximum} {chain[g].hex()}' for name,g,quota in spec]
        denied=[r.split()[0] for r in rows(log,'FILES') if ' 15 ' in r and "b'No free record or extent'" in r]
        assert denied==[','.join(['s',*str((a.maximum-1)*4096),'ret']),'s,8,1,9,2,ret']
        assert "b'Automatic capacity enabled'" in log
        assert single(log,'CAP_TAIL')=='4294967296 4294967232 128'
        return
    if case=='failure':
        put(b'safe',1)
        assert single(log,'FAILED_FLUSH')=='1 4096 2 1 1 2 2 26 '+chain[3].hex()
        assert single(log,'STALE_PRIMARY')=='1 1 18 '+chain[3].hex()
        assert log.count("b'Verified / Enter saves window' b'safe'")==2
        assert "b'Verified mirror / degraded'" in log and "b'Mirror rebuilt / verified'" in log
        return
    put(b'hi',1)
    put(b'hix',0)
    put(b'hix'.ljust(131072,b'\0'),1,64)
    put(b'hix',0)
    expected=[('mounted replacement 3 3 20 0 0',3),('automatic empty 2 2 32 1 0',3),
              ('remount empty 2 2 32 1 0',3),('edited empty 2 2 32 1 0',4),
              ('scaled empty 2 2 32 1 0',5),('rejected wrong 2 2 32 1 0',5),
              ('restored returned 3 3 24 1 1',5),('shrunk returned 3 3 24 1 1',6),
              ('cold replacement 3 3 24 0 0',6)]
    pids=[]
    for receipt,(state,gen) in zip(rows(log,'PRIMARY'),expected,strict=True):
        first,pid,root=receipt.rsplit(' ',2)
        assert first==state and root==chain[gen].hex() and int(pid)>0
        pids.append(pid)
    assert len(set(pids[:-1]))==1 and pids[-1]!=pids[0]
    media={int(g):(p,r) for g,p,r,_ in map(str.split,rows(log,'DISKS'))}
    assert len({media[g][0] for g in (3,4,5)})==1 and len({media[g][1] for g in (3,4,5)})==3
    assert [v.split()[0] for v in rows(log,'SCREEN')]==['promoted','restored']
    assert "b'Mirror rejected / degraded'" in log and "b'Mirror rebuilt / verified'" in log
    assert "b'Verified / Enter saves window' b'hix'" in log

def rejoin_audit(log,n,pair,chain,where,automatic=False):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    commits=rows(log,'COMMIT')
    for row,(name,data) in enumerate([(b'a',b'alpha'),(b'b',b'bravo')]):
        for length in (0,len(data)):
            a.put(row,name,length,data[:length].ljust(4096,b'\0'))
            assert chain[a.gen]==a.nv and commits[a.gen-1]==a.receipt
    media=[s.split() for s in rows(log,'DISKS')]
    assert [int(v[0]) for v in media]==[1,2,3,4,5]
    assert len({v[1] for v in media})==1 and len({v[2] for v in media})==5
    pc,partial,root=single(log,'PRIMARY_CUT').split()
    restored,final=single(log,'PRIMARY_RESUME').split()
    assert int(pc)==where and root==final==chain[5].hex()
    assert len({un(partial),un(restored),un(media[0][1])})==3
    assert single(log,'PRIMARY_COLD')==single(log,'PRIMARY_RESUME')
    assert log.count("b'Verified / Enter saves window' b'bravo'")==2
    assert log.count("b'Verified / Enter saves window' b'alpha'")==1
    assert "b'Verified / copies synchronized'" in log
    if automatic:
        assert single(log,'AUTOCUT')=='1 1 2 '+root
        assert single(log,'AUTOMATIC')=='1 1 0 3 3 20 2 2 '+root
    else:assert "b'Mirror rebuilt / verified'" in log
    key='f9,v ' if automatic else 'f9,m '
    mounts=[line for line in rows(log,'FILES') if line.startswith(key)]
    assert len(mounts)==3
    # The automatic job can finish between mounting and sampling the
    # desktop. A paired middle sample must carry the rebuild receipt.
    normal='Mounted / TPM verified' if automatic else 'Mounted / manual rejoin'
    assert mounts[0]==key+f"12 (1, 0, 0, 16, 0, 3, 0, 0, 0) b'{normal}' b''"
    assert mounts[2]==key+f"12 (5, 0, 0, 16, 2, 3, 2, 5, 0) b'{normal}' b''"
    middle=[key+f"12 (5, 0, 0, 16, 2, 2, 2, 5, 0) b'{normal}' b''"]
    if automatic:
        middle.append(key+"12 (5, 0, 0, 16, 2, 3, 2, 5, 0) b'Mirror rebuilt / verified' b''")
        middle.append(key+"12 (5, 0, 0, 16, 2, 2, 2, 5, 0) b'Rebuilding returned controller' b''")
    assert mounts[1] in middle

def active_audit(log,n,pair,chain):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    commits=rows(log,'COMMIT')
    for i,name,data,area in [(0,b'a',b'',0),(1,b'b',b'',1),(0,b'a',bytes(8<<20),2),(1,b'b',b'z',0)]:
        if data:a.cap=a.maximum
        a.put(i,name,len(data),data.ljust(4096,b'\0'),area=area)
        assert a.nv==chain[a.gen] and commits[a.gen-1]==a.receipt
    before,after,switch,grant,draft,root=single(log,'ACTIVE_SWITCH').split()
    assert 0<int(before)<int(after)<=2048
    assert (switch,grant,draft,root)==('1','32',"b'z'",chain[3].hex())
    media={int(g):(p,r) for g,p,r,_ in map(str.split,rows(log,'DISKS'))}
    assert len({media[g][0] for g in (3,4,5)})==1 and len({media[g][1] for g in (3,4,5)})==3
    digest,root=single(log,'ACTIVE_COLD').split()
    assert un(digest)!=un(media[5][0]) and un(root)==chain[5]
    assert single(log,'AUTOMATIC')=='1 1 0 3 3 24 2 2049 '+root
    assert single(log,'ACTIVE_RETURN')==f'2049 24 {digest} {root}'
    assert log.count("b'Verified / Enter saves window' b'z'")==2
    assert "b'Mirror rebuilt / verified'" in log and "b'Verified / copies synchronized'" in log

def owner_audit(log,n,pair,chain):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    for data in (b'',b'saved',b'savedx'):
        a.put(0,b'test',len(data),data.ljust(4096,b'\0'))
    assert rows(log,'ROOT')==[a.nv.hex()]*2
    assert single(log,'SYNCED')=='1 1 1 24'
    assert rows(log,'ADMISSION')==['primary-unplug 32 2 1','primary-return 32 2 1']
    keys='f9 v n t e s t ret ret s a v e d ret primary-unplug ret x ret k primary-return synced k f9 v ret'
    desk=rows(log,'DESK')
    assert [r.split()[0] for r in desk]==keys.split()
    assert "b'Verified / Enter saves window' b'savedx'" in desk[-1]
    assert "b'Verified mirror / degraded'" in log and "b'Mirror rebuilt / verified'" in log
    assert "b'Verified / copies synchronized'" in log
    assert [r.split()[0] for r in rows(log,'SCREEN')]==['session']*2

def spare_audit(log,n,pair,chain):
    a=Directory(pair,(n-33-112640-528)//8,chain[1])
    a.put(0,b'one',5,b'alpha'.ljust(4096,b'\0'))
    assert chain[2]==a.nv and rows(log,'COMMIT')[1]==a.receipt
    root=a.nv.hex()
    assert rows(log,'AUTOMATIC')==[v+' '+root for v in (
        '1 0 1 1 1 16 0 0','2 0 2 1 1 16 0 0','3 1 2 3 3 12 1 1')]
    image=bytearray((n-33-112640+8)*512)
    empty=H(image).hex()
    image[-1]=88
    assert rows(log,'UNTOUCHED')==[f'foreign {empty} {root}',f'occupied {H(image).hex()} {root}']
    image[-1]=0
    image[:40]=b'PZCOPY4I'+un(single(log,'VOLUME').split()[0])
    start=(8+264)*512
    image[start:start+131584]=a.meta
    start=(8+528)*512
    image[start:start+5]=b'alpha'
    assert single(log,'AUTOSPARE')==single(log,'SPARE_COLD')==f'{H(image).hex()} {root}'
    events=[s.split() for s in rows(log,'BAY')]
    assert [e[:2] for e in events]==[s.split() for s in (
        'eject empty','insert foreign','eject empty','insert occupied','eject empty','insert newctl','online newctl')]
    assert [int(e[2]) for e in events[:-1]]==[0,-1]*3
    assert int(events[-1][2])>=1<<31 and int(events[-1][2])%1048576==0
    assert [e[3:6] for e in events]==[['1','16','1']]*6+[['3','12','3']]
    assert len({int(e[6]) for e in events})==1 and int(events[0][6])>0
    assert "b'Verified / Enter saves window' b'alpha'" in log

def ports(text,enabled):
    slots=ast.literal_eval(text)
    assert [e[:4] for e in slots]==[(16,2,0,'added0'),(17,3,0,'added1')]
    bars=[e[4] for e in slots]
    assert all(1<<31<=v<1<<32 and v%1048576==0 for v in bars[:enabled])
    assert len(set(bars[:enabled]))==enabled and bars[enabled:]==[-1]*(2-enabled)

def expansion_audit(case,log,n,pair,where):
    prefix='\n'.join(s for s in log.splitlines() if not s.startswith(('DISKS ','COMMIT ')) or s.split()[1]=='1')
    chain=roots(prefix,n,'resident')
    grant=un(single(log,'VOLUME').split()[0])
    count=64 if case=='growth' else 37
    cap=2233+count
    a=Directory(pair,cap,chain[1],cap)
    a.version=b'PZFSP001'
    a.commit()
    commits=rows(log,'COMMIT')
    assert commits[1]==a.receipt
    chain.append(a.nv)
    media=[]
    for role in (3,4):
        img=bytearray((count+1)*4096)
        img[:48]=b'PZXPAIR1'+grant+struct.pack('<II',(count+1)*8,role)
        media.append(img)
    hashes=' '.join(H(img).hex() for img in media)
    if case=='growth':
        for row,name,size,data,page in [(0,b'a',0,bytes(4096),0),(0,b'a',2250*4096,bytes(2250*4096),1),
                (1,b'b',0,bytes(4096),0),(1,b'b',5,b'vault'.ljust(4096,b'\0'),2251)]:
            a.put(row,name,size,data,area=page)
            assert commits[a.gen-1]==a.receipt
            chain.append(a.nv)
        assert single(log,'UNPAIRED')=='4294967274 2233 '+chain[1].hex()
        assert single(log,'MISSING')=='1 4 4294967266 '+a.nv.hex()
        page,lba,pid=map(int,single(log,'EXTRA_LBA').split())
        assert (page,lba)==(2251,(2251-2233+1)*8) and pid>0
        for img in media:img[lba*512:lba*512+5]=b'vault'
        final=' '.join(H(img).hex() for img in media)
        assert single(log,'DAMAGE')==f'extraA.img {lba*512}'
        assert "b'Replica read / K to repair' b'vault'" in log
        assert "b'Verified / Enter saves window' b'vault'" in log
        assert single(log,'SCREEN').startswith('expanded ')
        for text,enabled in zip(rows(log,'PORTS'),(1,2,2),strict=True):ports(text,enabled)
        tags=[('grown',2),('opened',3),('crossed',4),('gap',5),('written',6),('healed',6)]
    else:
        assert single(log,'EXPANSION_CUT')==f'{where} {chain[1].hex()} {chain[2].hex()} {hashes}'
        assert single(log,'ORIGINAL')=='2233 0 '+chain[1].hex()
        tags=[('retry',2),('cold',2),('duplicate',2)]
    assert rows(log,'PHYSICAL')==[f'{tag} {g} {cap} {final if g==6 else hashes} {chain[g].hex()}' for tag,g in tags]
    assert len(commits)==a.gen
    images={}
    expected=[1,2,3,4,5,6,6,6,6,6] if case=='growth' else [1,2,2,2,2,2]
    assert [int(line.split()[0]) for line in rows(log,'DISKS')]==expected
    for line in rows(log,'DISKS'):
        g,p,r,root=line.split()
        gen=int(g)
        assert un(root)==chain[gen] and un(p)!=un(r) and images.setdefault(gen,(p,r))==(p,r)
    assert sorted(images)==list(range(1,a.gen+1))
    return chain

def guard_audit(log,chain):
    images=rows(log,'DISKS')
    assert len(images)==4 and len(set(images))==1
    expected=[]
    for case in ('wrong','unequal','occupied'):
        drive=bytearray((19 if case=='unequal' else 18)*4096)
        if case=='occupied':drive[-1]=88
        expected.append(f'{case} 4294967274 2233 {H(bytes(18*4096)).hex()} {H(drive).hex()} {chain[1].hex()}')
    assert rows(log,'EXPANSION_DENIED')==expected
    assert log.count("b'Verified / copies synchronized'")==3

def volume_audit(log,pair,chain,combined=False):
    a=Directory(pair,2265,chain[1],2265)
    a.version=b'PZFSP001'
    a.commit()
    if combined:
        a.put(0,b'a',0,bytes(4096))
        a.put(0,b'a',2240*4096,bytes(2240*4096))
        a.put(1,b'b',0,bytes(4096))
        assert a.put(1,b'b',2,b'ok'.ljust(4096,b'\0'))==2241
        headers=[]
        grant=un(single(log,'VOLUME').split()[0])
        for role in (3,4):
            hdr=b'PZXPAIR1'+grant+struct.pack('<II',33*8,role)
            headers.append(H((hdr.ljust(9*4096,b'\0')+b'ok').ljust(33*4096,b'\0')).hex())
        assert rows(log,'EXPANDED_PAIR')==['2241 72 '+' '.join(headers)]*2
        assert rows(log,'ADMISSION')==['primary-unplug 64 2 1','primary-return 64 2 1']
        assert single(log,'SYNCED')=='1 1 2241 24'
        keys='f9 v add:32 e n a ret s 9 1 7 5 0 4 0 ret n b ret primary-unplug ret o k ret primary-return synced k f9 v down ret'
    else:
        for word in (b'',b'ok'):a.put(0,b't',len(word),word.ljust(4096,b'\0'))
        keys='f9 v add:32 e n t ret ret o k ret k f9 v ret'
    assert rows(log,'ROOT')==[a.nv.hex()]*2
    pages,devices=single(log,'HOTADD').split(' ',1)
    assert pages=='32'
    ports(devices,0)
    desk=rows(log,'DESK')
    assert [s.split()[0] for s in desk]==keys.split()
    assert "b'Verified / Enter saves window' b'ok'" in desk[-1]
    assert "b'Paired disks added'" in log and "b'Verified / copies synchronized'" in log
    assert [r.split()[0] for r in rows(log,'SCREEN')]==['session']*2

def swap_audit(log,pair,chain):
    model=Directory(pair,2241,chain[1],2241)
    model.version=b'PZFSP001';model.commit()
    model.version=b'PZFSU001';model.cap=model.maximum=2249;model.commit()
    model.put(0,b'a',0,bytes(4096))
    model.put(0,b'a',9142272,bytes(9142272))
    model.put(1,b'b',0,bytes(4096))
    assert model.put(1,b'b',2,b'hi'.ljust(4096,b'\0'))==2233
    token=un(single(log,'VOLUME').split()[0])
    originals=[]
    for role in (3,4):
        header=b'PZXPAIR1'+token+struct.pack('<II',72,role)
        digest=H((header.ljust(4096,b'\0')+b'hi').ljust(9*4096,b'\0'))
        originals.append(f'{role-2} {digest.hex()}')
    assert rows(log,'RETIRED')==originals
    assert rows(log,'REPLACED')==[f'{i} 8 {i} {model.nv.hex()}' for i in (1,2)]
    assert rows(log,'ROOT')==[model.nv.hex()]*3
    for count,s in zip((2,4),rows(log,'HOTADD'),strict=True):
        pages,devices=s.split(' ',1)
        assert pages=='8'
        slots=ast.literal_eval(devices)
        assert [e[:4] for e in slots]==[(16+i,2+i,0,'added'+str(i)) for i in range(count)]
        assert [e[-1] for e in slots[-2:]]==[-1,-1]
        if count==4:ports(str(slots[:2]),2)
    keys='f9 v add:8 e add:8 e n a ret s 9 1 4 2 2 7 2 ret n b ret ret h i ret f9 v swap:1 swap:2 down ret f9 v down ret esc k'
    assert [r.split()[0] for r in rows(log,'DESK')]==keys.split()
    cold=[s for s in rows(log,'DESK') if s.startswith('ret 14 (7,')]
    assert len(cold)==2
    assert all(s.startswith("ret 14 (7, 1, 2, 0, 0, 0, 0, 2, 0) b'Verified / Enter saves window' b'hi' 2 0 ") for s in cold)
    assert "b'Verified / copies synchronized'" in log
    assert [r.split()[0] for r in rows(log,'SCREEN')]==['session']*3

def tier_audit(log,n,pair,where,scenario):
    prefix='\n'.join(s for s in log.splitlines() if not s.startswith(('DISKS ','COMMIT ')) or s.split()[1]=='1')
    chain=roots(prefix,n,'resident')
    grant=un(single(log,'VOLUME').split()[0])
    a=Directory(pair,2233,chain[1])
    images=[]
    expected=[]
    commits=rows(log,'COMMIT')
    def check():
        assert a.receipt==commits[a.gen-1]
        chain.append(a.nv)
    def capture(tag):
        expected.append(' '.join([tag,str(a.gen),str(a.maximum),*(H(b).hex() for b in images),a.nv.hex()]))
    for stamp in (b'PZFSP001',b'PZFSU001'):
        a.maximum+=16
        a.cap=a.maximum
        a.version=stamp
        for _ in range(2):
            h=b'PZXPAIR1'+grant+struct.pack('<II',136,3+len(images))
            images.append(bytearray(h.ljust(17*4096,b'\0')))
        a.commit();check()
        if a.gen==2:prior=H(a.meta).hex()
        if a.gen==2 or scenario!='upgrade':capture('grow')
    if scenario=='upgrade':
        for tag in ('retry','cold','limit'):capture(tag)
        assert single(log,'UPGRADE_CUT')==f'{where} {chain[2].hex()} {chain[3].hex()} {H(a.meta).hex()}'
        assert single(log,'ORIGINAL_PAIR')==f'2249 1 {chain[2].hex()} {prior}'
        assert len(commits)==3 and rows(log,'TIERS')==expected
        assert [int(r.split()[0]) for r in rows(log,'DISKS')]==[1,2]+[3]*5
        seen={}
        for rec in rows(log,'DISKS'):
            g,p,r,root=rec.split()
            assert seen.setdefault(g,rec)==rec and un(root)==chain[int(g)] and un(p)!=un(r)
        return chain
    if scenario=='fence':
        capture('returned')
        assert len(commits)==3 and rows(log,'TIERS')==expected
        stale=bytearray(images[2])
        stale[:8]=b'PZXWORK1';stale[48:80]=chain[2]
        assert rows(log,'FENCED')==[f'{case} 4294967291 {H(img).hex()} {a.nv.hex()}'
            for case,img in zip(('both','split','role','stale'),(images[2],images[2],images[3],stale))]
        assert log.count("b'Volume unavailable'")==4
        seen={}
        assert [int(r.split()[0]) for r in rows(log,'DISKS')]==[1,2]+[3]*8
        for rec in rows(log,'DISKS'):
            g,p,r,root=rec.split()
            assert seen.setdefault(g,rec)==rec and un(root)==chain[int(g)] and un(p)!=un(r)
        return chain
    a.put(0,b'a',0,bytes(4096));check()
    a.put(0,b'a',9207808,bytes(9207808));check();capture('first')
    for i,name,data in [(1,b'b',b'bravo'),(2,b'c',b'cello')]:
        a.put(i,name,0,bytes(4096));check()
        assert a.put(i,name,5,data.ljust(4096,b'\0'))==2248+i
        for b in images[2:]:b[i*4096:i*4096+5]=data
        check()
    for tag in ('second','fenced','replaced','cold','resumed'):capture(tag)
    partial=bytearray(images[-1])
    partial[:8]=b'PZXWORK1';partial[48:80]=a.nv
    partial[8192:]=bytes(len(partial)-8192)
    assert single(log,'TIER_CUT')==f'{where} {H(partial).hex()} {a.nv.hex()}'
    a.put(3,b'd',0,bytes(4096));check()
    capture('writable');capture('final')
    assert len(commits)==10 and rows(log,'TIERS')==expected
    assert rows(log,'DETACHED')==['5 3 2265']*4+['6 3 2265']
    assert rows(log,'REJOIN')==[f'{i} 0 {i} 5 0 0 4294967291' for i in range(1,4)]+['4 1 3 0 1 16 0','1 1 0 0 1 16 0']
    assert "b'Expansion offline / read-only' b'z'" in log
    assert log.count("b'Verified / Enter saves window' b'cello'")==2
    assert "b'Verified / Enter saves window' b'bravo'" in log
    order=['TIERS second ','DETACHED 5 ',"b'Expansion offline / read-only' b'z'",'TIERS fenced ',
           'REJOIN 4 ','TIERS replaced ','TIERS cold ','DETACHED 6 ','TIER_CUT ','REJOIN 1 1 ','TIERS resumed ','TIERS writable ','TIERS final ']
    offsets=[log.index(mark) for mark in order]
    assert offsets==sorted(offsets)
    disks=rows(log,'DISKS')
    assert [int(r.split()[0]) for r in disks]==[1,2,3,5]+[9]*6+[10]*4
    seen={}
    for rec in disks:
        g,p,r,root=rec.split()
        assert seen.setdefault(g,rec)==rec and un(root)==chain[int(g)] and un(p)!=un(r)
    return chain

def verify(case,log,retained=False):
    n,boots,ops,end,mutations=CASES[case]
    assert log.splitlines()[-1].startswith('PASS ') and 'Traceback' not in log
    size,eui,pair,*_=single(log,'PROFILE').split()
    assert int(size)==n
    l,driver,manager=identity(n,int(eui),bytes.fromhex(pair))
    assert single(log,'RESIDENT')==driver and single(log,'DESKTOP')==manager
    if case in ('scale','wave'):
        chain=concurrent(case,log,n,bytes.fromhex(pair))
    elif case=='mixed':chain=check_mixed(log,n,bytes.fromhex(pair))
    elif case in ('burst','pool','sixtyfour','fleet'):chain=burst(log,n,bytes.fromhex(pair),{'burst':16,'pool':32,'sixtyfour':64,'fleet':96}[case])
    elif case in ('growth','enroll'):chain=expansion_audit(case,log,n,bytes.fromhex(pair),l['j_before_publish'])
    elif case in ('tier','fence','upgrade'):
        where=l['j_before_publish'] if case=='upgrade' else l['j_x_copied']
        chain=tier_audit(log,n,bytes.fromhex(pair),where,case)
    elif case=='extents':chain=extents(log,n,bytes.fromhex(pair))
    else:chain=roots(log,n,'resident')
    if case in ('failover','failure','capacity'):primary_audit(case,log,n,bytes.fromhex(pair),chain)
    if case=='readfault':
        a=Directory(bytes.fromhex(pair),(n-33-112640-528)//8,chain[1])
        a.put(0,b'one',5,b'alpha'.ljust(4096,b'\0'))
        assert chain[2]==a.nv and rows(log,'COMMIT')[1]==a.receipt
        assert single(log,'FAILED_READ')=='1 0 2 1 1 2 2 29 '+a.nv.hex()
        assert log.count("b'Verified / Enter saves window' b'alpha'")==3
        assert "b'Verified mirror / degraded'" in log and "b'Verified / copies synchronized'" in log
    if case in ('resume','restart'):rejoin_audit(log,n,bytes.fromhex(pair),chain,l['j_restore_next'],case=='restart')
    if case=='guard':guard_audit(log,chain)
    if case=='swap':swap_audit(log,bytes.fromhex(pair),chain)
    if case=='spare':spare_audit(log,n,bytes.fromhex(pair),chain)
    if case in ('volume','combined'):volume_audit(log,bytes.fromhex(pair),chain,case=='combined')
    if case=='active':active_audit(log,n,bytes.fromhex(pair),chain)
    if case=='owner':owner_audit(log,n,bytes.fromhex(pair),chain)
    if case=='resync':resync(log,n,bytes.fromhex(pair),chain,l['j_rebuild_next'])
    if case=='replacement':replacement(log,n,bytes.fromhex(pair),chain)
    if case=='fragment':check_fragment(log,chain,bytes.fromhex(pair),(n-33-112640-528)//8)
    pci=rows(log,'CONTROLLERS')
    assert len(pci)==boots
    for i,raw in enumerate(pci):
        devices=ast.literal_eval(raw)
        single_ctrl=(case=='repair' and i==0) or (case=='scale' and i==2)
        dock=case in ('replacement','resync','spare') or (case=='drill' and i>0)
        bridge=case in ('upgrade','fence','swap','tier','failover','failure','owner','readfault','resume','active','restart','growth','enroll','guard','volume','combined')
        targets=[(11,'primarybay' if bridge else 'replacement')]+([] if single_ctrl else [(12,'dock' if dock else 'copyctl')])
        assert [(slot,name) for slot,name,bar in devices]==targets
        assert len(set(b for _,_,b in devices))==len(devices)
        assert all((b>=1<<31 and b%4096==0) if ident in ('dock','primarybay') else (b>=1<<32 and b%16384==0) for _,ident,b in devices)
    assert len(chain)==end+1
    if case in ('background','latency'):
        large_records(case,log,chain,bytes.fromhex(pair),(n-33-112640-528)//8)
    qmp=rows(log,'QMP')
    expected=1+boots+len(ops.split())
    resident=expected-ops.count('!')
    assert len(qmp)==expected and len(rows(log,'PZLIVE02'))==resident
    assert all(row.startswith('tcg KVM enabled False TPM ') and "'tpm-tis'" in row and "'emulator'" in row for row in qmp)
    assert rows(log,'PASS private')==['RW/NX pages 2478 user roots 2 no W+X']*resident
    assert rows(log,'ORDINARY')==(['0 0','1 1']+['1 0']*7 if case=='repair' else ['1 0']*boots)
    assert len(rows(log,'GUEST'))==len(rows(log,'RESULT'))==len(ops.split())
    for op,res,guest in zip(ops.split(),rows(log,'RESULT'),rows(log,'GUEST')):
        action,seq,status,p,r,box,spare,root,elapsed=res.split()
        tag,g,events=guest.split(' ',2)
        deny=op.startswith('!')
        op=op.lstrip('!')
        assert action==tag==op and seq==g and status==('deny' if deny else 'ok') and spare=='0'
        assert 0<float(elapsed)<math.inf
        if deny:
            assert seq=='3' and un(root)==chain[3] and p==r==box=='0'
            assert ast.literal_eval(events)[:3]==['AUTHORIZED','DEVICES','LAYOUT']
            assert 'DONE' not in events and 'COMMITTED' not in events
            continue
        gen=int(seq)+int(op in ('format','put'))
        assert un(root)==chain[gen] and ast.literal_eval(events)[-1]=='DONE'
        assert (int(p),int(r),int(box))=={'format':(165376,131584,0),'get':(0,0,4608),'list':(0,0,131584),
          'put':(197120,197120,0) if case=='edges' else (139776,139776,0) if case=='repair' and seq=='1' else (135680,135680,0)}[op]
    live=rows(log,'LIVE')
    assert [line.split()[0] for line in live]==mutations.split()
    times=[]
    indices={'latency':[2,3,4],'background':[2,3,4,6],'rebind':[2,3,4,5,6,7,8,9,11]}.get(case,range(end-len(live)+1,end+1))
    for seq,item in zip(indices,live,strict=True):
        _,index,root,elapsed=item.split()
        assert int(index)==seq and chain[seq]==un(root)
        assert math.isfinite(float(elapsed)) and float(elapsed)>0
        times.append(float(elapsed))
    for line in rows(log,'SCREEN'):
        name,k,mode,digest,tag,*rect=line.split()
        assert k=='2' and mode=='1' and tag=='damage' and len(rect)==4
        un(digest)
        if retained and case in ('flow','background','wide','parallel','wave','replacement','failover','growth'):
            assert name in {'empty','large','tail','middle','background','search','application','wide','max','parallel','pairdone','eight','degraded','rebuilt','promoted','restored','expanded'}
            with Image.open(HERE/(name+'.png')) as im:
                assert im.size==(1280,960) and c.sha(im.convert('RGB').tobytes())==digest
    if case=='flow':
        assert [x.split()[0] for x in rows(log,'SCREEN')]==['empty','large','tail','middle']
        data=bytearray(2097217)
        data[:4]=b'zero';data[-1]=65;data[1048576]=171
        assert [s.split()[-1] for s in rows(log,'ALLOC')][-2:]==[c.sha(data)]*2
        assert 'Save or Esc before moving' in log and 'Volume unmounted' in log and 'FILES ret,f7 14 (10, 0, 1, 0, 0, 0, 0, 2097217' in log
    elif case=='latency':
        keys=rows(log,'FRAMEKEY')
        assert len(keys)==20
        for ix,row in enumerate(keys):
            active,key,ms,*nums=row.split()
            assert int(active)==ix//10 and key==['down','up'][ix%2] and 0<float(ms)<8000
            old,new=list(map(int,nums[:8])),list(map(int,nums[8:]))
            assert len(new)==8 and old[0]==new[0]==2*int(active) and old[1]==new[1]
            assert old[7]==new[7]==1 and old[6]+1==new[6]
            if int(active):assert old[2]<new[2] and old[3]<new[3]<=old[4]==new[4]==32769
        stats=rows(log,'LATENCY')
        assert len(stats)==2
        for ix,row in enumerate(stats):
            tag,count,median,maximum=row.split()
            values=[float(v.split()[2]) for v in keys[ix*10:ix*10+10]]
            assert int(tag)==ix and int(count)==10 and float(median)==round(statistics.median(values),3) and float(maximum)==max(values)
        length,digest,t,slices=single(log,'LARGE').split()
        assert length=='134217729' and single(log,'TAIL')=='134217728 00'
        assert digest==digests(b'test',int(length))[0] and 0<float(t)<math.inf and int(slices)>1024
        assert rows(log,'ALLOC')[-1].split()[-3:]==['32769',length,digest]
    elif case=='background':
        done,total,width=map(int,single(log,'PROJECTED').split())
        assert 5600<=done<total==24577 and width==382*done//total
        assert [z.split()[0] for z in rows(log,'SCREEN')]==['background','search','application']
        actions=rows(log,'OVERLAP')
        assert [v.split()[0] for v in actions]=='f10 g o f11 tab f9 f1 ret a f7'.split()
        first=list(map(int,single(log,'RUNNING').split()))
        assert first[:2]==[2,6] and first[7]==21
        last=first
        for row,mode in zip(actions,[3,3,3,4,5,21,1,0,0,0],strict=True):
            key,*nums,seconds=row.split()
            old,new=list(map(int,nums[:8])),list(map(int,nums[8:]))
            assert len(new)==8 and old[:2]==new[:2]==[2,6] and old[4]==new[4]==24577
            assert all(last[i]<=old[i]<new[i] for i in (2,3,5,6)) and old[7]==last[7] and new[7]==mode
            assert 0<float(seconds)<3
            last=new
        fields=single(log,'DETACHED').split()
        assert fields[:2]==['3','6'] and fields[3:5]==['24577','24577'] and fields[7]=='0'
        assert float(fields[-1])==max(float(entry.split()[-1]) for entry in actions)
        assert single(log,'LARGE')=='100663419 a2113e71c2c2bddb0ee0e2d385057183c6eb12e6d1079fdf0560c14849153a05'
        assert single(log,'TAIL')=='100663360 A5'
        assert rows(log,'ALLOC')[-1].split()[-2:]==single(log,'LARGE').split()
    elif case=='cancel':
        assert rows(log,'BOUND')==['18446744073709551616 Invalid value','99999999999999999999 Invalid value','4294967295 No free','67108865 No free']
        cancellations=rows(log,'CANCEL')
        assert len(rows(log,'INTERRUPTED'))==len(cancellations)==5
        for row,op,gen in zip(cancellations,['resize','open','seek','save','copy'],[3,4,4,4,5],strict=True):
            name,status,serial,slices,page,total,beat,frame,mode,jobs,num,root=row.split()
            assert name==op and status=='2' and int(slices)>0 and 0<int(page)<int(total)==8193
            assert mode=='21' and jobs=='jobs' and int(num)==1+(op=='seek') and un(root)==chain[gen]
        assert rows(log,'ALLOC')[-1].split()[-1]==rows(log,'ALLOC')[-2].split()[-1]
    elif case=='edges':
        assert len(rows(log,'REFUSED'))==12 and len(rows(log,'POINTER'))==2
        assert 'Text limit reached' in log and 'SCREEN confirm' in log
    elif case=='repair':
        assert rows(log,'DENIED')==[k+' '+chain[3+(k=='replay')].hex() for k in ['absent','identity','role','layout','replay']]
        assert rows(log,'REPAIRED')==['139776 4096','0 131584']
        assert log.count('Storage error / mount again')==2 and 'Replica read / K to repair' in log
    elif case=='power':
        assert rows(log,'CUT')==['mirror (0, 0, 0) (4096, 0, 4096)','primary (4096, 0, 4096) (4096, 1, 0)',
                'mirror-slot (4096, 1, 0) (8192, 1, 4096)','primary-slot (8192, 1, 4096) (135680, 34, 0)',
                'flush (4096, 0, 4096) (4096, 1, 0)']
        assert rows(log,'PRESERVED')==[k+' '+chain[2].hex() for k in ['mirror','primary','mirror-slot','primary-slot','flush']]
        labels=('j_before_publish','j_published')
        assert rows(log,'BOUNDARY')==[f'{k} {l[k]} 135680 135680' for k in labels]
        assert rows(log,'TPM')==[k+' '+chain[ix].hex() for ix,k in enumerate(labels,2)]
        assert log.count("b'old'")==7 and "b'Verified / Enter saves window' b'new'" in log
    elif case=='timeout':
        delays=list(map(int,single(log,'DELAYED').split()))
        assert len(delays)==6 and all(delays[i+3]>delays[i] for i in range(3))
        value,elapsed=single(log,'QUARANTINE').split()
        assert value=='0x80000009' and float(elapsed)>0 and "b'persisted'" in log
    elif case=='wide':
        assert [v.split()[0] for v in rows(log,'SCREEN')]==['wide','max']
        assert '18446744073709551616' in log and 'File length overflow' in log
        assert rows(log,'COLD')==['18446744073709551615 18446744073709551552 FE','72057594037936128 5A 4294967296 CD 4294967302 A5']
        a=Directory(bytes.fromhex(pair),10426,chain[1])
        prefix=b'hello'.ljust(4096,b'\0')
        blocks={}
        observations=[]
        def write(index,size,raw,area,pre=1):
            a.put(index,b'copy' if index else b'test',size,raw,pre,area)
            assert a.nv==chain[a.gen] and rows(log,'COMMIT')[a.gen-1]==a.receipt
            observations.append(f'{a.gen} {index} {size} {area} {len(raw)//4096} {c.sha(raw)}')
        def byte(pos,value):
            base=(pos-4096)//4032*4032+4096
            blocks.setdefault(base,bytearray(4032))[pos-base]=value
        four=1<<32
        last=(1<<64)-1
        write(0,0,bytes(4096),0,0)
        write(0,5,prefix,1,0)
        write(0,four+7,prefix,0)
        byte(four+6,165)
        write(0,four+7,overlay(prefix,blocks),1)
        write(0,last,overlay(prefix,blocks),3)
        byte(last-1,254)
        write(0,last,overlay(prefix,blocks),0)
        byte(72057594037936128,90)
        write(0,last,overlay(prefix,blocks),3)
        byte(four,205)
        write(0,last,overlay(prefix,blocks),7)
        write(1,last,overlay(prefix,blocks),0)
        blocks.clear();byte(four,205)
        write(0,four+1,overlay(prefix,blocks),11)
        write(0,last,overlay(prefix,blocks),4)
        write(0,3,b'hel'.ljust(4096,b'\0'),6,0)
        assert rows(log,'FILE64')==observations
    elif case=='parallel':
        assert [r.split()[0] for r in rows(log,'SCREEN')]==['parallel','pairdone']
        assert "FILES u 12" in log and log.count('File or lane busy')>=2
        history=rows(log,'PAIR')
        assert len(history)==4
        for i,record in enumerate(history):
            now=list(map(int,record.split()))
            assert len(now)==16 and now[:2]==[2,7] and now[6:8]==[2,1]
            assert now[4:6]==[20482,6144] and now[10:12]==[2,20480]
            assert 0<now[2]<6144 and 0<now[8]<20480 and now[13]>0
            if i:assert all(old[q]<now[q] for q in (2,3,8,9,12,13,14,15))
            old=now
        gen,root,pages,elapsed=single(log,'INTERMEDIATE').split()
        assert gen=='5' and un(root)==chain[5] and now[8]<int(pages)<20480
        pairs,dual,refused,done=single(log,'DRAINED').split()
        assert int(pairs)>=now[13] and int(dual)>=now[12] and refused=='1' and 0<float(elapsed)<float(done)<math.inf
        assert rows(log,'REOPEN')==['25165824 25165760','83886080 83886016']
        assert dual_roots(bytes.fromhex(pair),35002,chain[1],False)==tuple(chain[2:])
    elif case=='queues':
        pending=[list(map(int,line.split())) for line in rows(log,'PENDING')]
        assert len(pending)==2
        for entry,fields in zip(pending,[(1,2,1,113168,c.j.BUF),(2,1,1,552,c.j.buffer(1))]):
            assert tuple(entry[:5])==fields
            head,tail,cid,phase,observed=entry[5:]
            assert 0<=head<16 and tail==(head+1)%16 and phase in (0,1) and observed==1-phase
        assert all(p[7]>0 for p in pending)
        p,r,overlap=map(int,single(log,'SPLIT').split())
        assert (p,r)==(1,2) and overlap>0
        first,active,count=single(log,'INDEPENDENT').split()
        assert first=='first' and active=='2' and int(count)>0
        assert single(log,'CANCELLED')=='4096 1 0 4096 1 0 '+chain[3].hex()
    elif case=='rebind':
        gen,idx,pages=map(int,single(log,'EDITING').split())
        assert (gen,idx)==(9,1) and 0<pages<12289
        assert single(log,'REBOUND')=='11 2 bluex' and 'Name already exists' in log
        assert 'FILES esc,down,down,ret 14 (11, 2,' in log and "b'bluex'" in log
        assert len(rows(log,'ALLOC'))==8
        assert rows(log,'ALLOC')[-2].split()[1]=='0' and rows(log,'ALLOC')[-1].endswith(' 5 '+c.sha(b'bluex'))
    elif case=='recovery':
        page,limit,gen,root=single(log,'CUT64').split()
        assert gen=='6' and un(root)==chain[6] and 0<int(page)<int(limit)==12288
        assert single(log,'SURVIVED')=='4294967296 AB 0'
        pos=113168*512+12292*4096+64+((1<<32)-4096)%4032
        assert single(log,'DAMAGE')==f'release.img {pos}'
        assert single(log,'REPAIRED64')==f'{pos} 8192 0 {root}'
        assert dual_roots(bytes.fromhex(pair),18617,chain[1],True)==tuple(chain[2:])
    elif case=='copies':
        maximum=(n-33-112640-528)//8
        a=Directory(bytes.fromhex(pair),maximum,chain[1],maximum)
        def check():
            assert a.nv==chain[a.gen] and a.receipt==rows(log,'COMMIT')[a.gen-1]
        a.commit();check()
        limit=(1<<64)-1
        copies=[]
        for i,pages in enumerate((1024,8192)):
            name=(b'a',b'b')[i]
            prefix=bytes(pages*4096)
            a.put(i,name,0,bytes(4096));check()
            a.put(i,name,len(prefix),prefix);check()
            a.put(i,name,limit,prefix,pages);check()
            begin=len(prefix)+(limit-1-len(prefix))//4032*4032
            page=bytearray(4032)
            page[limit-1-begin]=[170,187][i]
            raw=overlay(prefix,{begin:page})
            a.put(i,name,limit,raw,pages);check()
            copies.append(raw)
        state=list(map(int,single(log,'COPIES').split()))
        assert len(state)==9 and state[0:3]==[41,17411,1025] and state[4:7]==[41,9218,8193]
        assert 0<=state[3]<1025 and 0<state[7]<8193 and state[8]>0
        assert a.plan(8193)==9218 and a.plan(1025,[(9218,17411)])==17411
        a.put(3,b'y',limit,copies[0],1024,17411);check()
        a.put(2,b'z',limit,copies[1],8192,9218);check()
        assert rows(log,'COPYTAIL')==[f'{i} {limit} {limit-63} {v}' for i,v in enumerate(['AA','BB','BB','AA'])]
        assert len([r for r in rows(log,'DISKS') if r.startswith('12 ')])==4
    elif case=='compat':
        a=Directory(bytes.fromhex(pair),(n-33-112640-528)//8,chain[1])
        raw=b'legacy'.ljust(4096,b'\0')
        a.put(0,b'one',6,raw)
        assert a.nv==chain[2] and a.receipt==rows(log,'COMMIT')[1]
        a.put(0,b'one',1<<32,raw,1)
        assert a.nv==chain[3] and a.receipt==rows(log,'COMMIT')[2]
        assert single(log,'UPGRADED')=='3 PZFSL001 '+chain[3].hex()
        assert single(log,'LEGACY')==f'4294967296 4294967232 {chain[3].hex()}'
        assert len([r for r in rows(log,'DISKS') if r.startswith('3 ')])>=5
    elif case in ('demo','drill'):
        a=Directory(bytes.fromhex(pair),(n-33-112640-528)//8,chain[1])
        a.put(0,b'test',0,bytes(4096))
        raw=b'saved'.ljust(4096,b'\0')
        a.put(0,b'test',5,raw)
        checkpoints=[a.nv.hex()]*2
        if case=='drill':
            checkpoints.append(a.nv.hex())
            assert rows(log,'REFUSED')==['FileExistsError']*2
            assert [s.split()[:2] for s in rows(log,'BAY')]==[['before','copyctl'],['eject','empty'],['insert','newctl']]
            assert "b'Mirror rebuilt / verified'" in log
        else:
            a.put(0,b'test',4294967303,raw,1)
            buf=bytearray(4032)
            idx=(4294967302-4096)%4032
            buf[idx]=165
            a.put(0,b'test',4294967303,overlay(raw,{4294967302-idx:buf}),1)
            checkpoints+=[a.nv.hex()]*2
            assert [r.split()[0] for r in rows(log,'SCREEN')]==['session']*4
            desk=rows(log,'DESK')
            keys='f9 v n t e s t ret ret s a v e d +ret wait f9 v ret f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret f9 v ret f7'
            assert [r.split()[0] for r in desk]==keys.split()
            assert "b'000000000000A5' 4294967303 4294967296" in desk[-1]
        assert rows(log,'ROOT')==checkpoints and "b'Verified / Enter saves window' b'saved'" in log
    return expected,boots,times
def main(folder):
    c.export(False)
    vms=ordinary=0
    samples=[]
    for case in CASES:
        data=(folder/(case+'.log')).read_text()
        count,os_boot,durations=verify(case,data,folder.resolve()==HERE)
        print('PASS',case,'VMs',count,'ordinary',os_boot,'timed commits',len(durations))
        vms+=count;ordinary+=os_boot;samples+=durations
    print('TOTAL',vms,'ordinary',ordinary,'timed',len(samples),'median_s',statistics.median(samples),'max_s',max(samples))
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
