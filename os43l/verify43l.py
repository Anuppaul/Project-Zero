"""Check linked guest regions, VM receipts, TPM transitions and the retained scanouts."""
import sys,struct,statistics,math,ast,hashlib
from pathlib import Path
from functools import lru_cache
from PIL import Image
from oracle43l import Directory,overlay
import components43l as c
from verify43i import H,un,rows,single,roots
HERE=c.HERE
# sectors, ordinary boots, maintenance sequence, last audited generation, desktop mutations
CASES={'flow':(196613,2,'format',10,'grow '+'put '*6+'rename delete'),
       'latency':(458757,2,'format',5,'grow put put'),
       'background':(524293,2,'format',6,'grow put put put'),
       'cancel':(262144,2,'format put',6,'grow put put put'),
       'edges':(135169,1,'format put list',13,'delete '+'put '*7+'delete put rename'),
       'repair':(163847,9,'format put put get',4,'rename'),
       'power':(147457,8,'format put',3,''),
       'timeout':(147457,1,'format put',2,''),
       'drill':(196613,2,'format',1,''),
       'wide':(196613,2,'format',13,''),
       'parallel':(393221,2,'format',6,''),
       'queues':(135169,2,'format put put',3,''),
       'rebind':(327681,2,'format',11,'grow '+'put '*6+'delete put'),
       'recovery':(262144,3,'format',6,''),
       'copies':(327681,2,'format',12,''),
       'compat':(131072,2,'format put !list !put',3,''),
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

def verify(case,log,retained=False):
    n,boots,ops,end,mutations=CASES[case]
    assert log.splitlines()[-1].startswith('PASS ') and 'Traceback' not in log
    size,eui,pair,*_=single(log,'PROFILE').split()
    assert int(size)==n
    l,driver,manager=identity(n,int(eui),bytes.fromhex(pair))
    assert single(log,'RESIDENT')==driver and single(log,'DESKTOP')==manager
    chain=roots(log,n,'resident')
    assert len(chain)==end+1
    if case in ('background','latency'):
        large_records(case,log,chain,bytes.fromhex(pair),(n-33-112640-528)//8)
    qmp=rows(log,'QMP')
    expected=1+boots+len(ops.split())
    resident=expected-ops.count('!')
    assert len(qmp)==expected and len(rows(log,'PZLIVE02'))==resident
    assert all(row.startswith('tcg KVM enabled False TPM ') and "'tpm-tis'" in row and "'emulator'" in row for row in qmp)
    assert rows(log,'PASS private')==['RW/NX pages 392 user roots 2 no W+X']*resident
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
        if retained and case in ('flow','background','wide','parallel'):
            assert name in {'empty','large','tail','middle','background','search','application','wide','max','parallel','pairdone'}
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
        for entry,fields in zip(pending,[(1,2,1,113168,c.j.BUF),(2,1,2,552,c.j.BUF+c.j.STRAND)]):
            assert tuple(entry[:5])==fields
            head,tail,cid,phase,observed=entry[5:]
            assert 0<=head<16 and tail==(head+1)%16 and phase in (0,1) and observed==1-phase
        assert pending[0][7]==pending[1][7]+1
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
            assert rows(log,'REFUSED')==['FileExistsError']*2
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
