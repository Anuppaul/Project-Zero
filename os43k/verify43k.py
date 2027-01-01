"""Check linked guest regions, VM receipts, TPM transitions and the retained scanouts."""
import sys,struct,statistics,math,ast,hashlib
from pathlib import Path
from functools import lru_cache
from PIL import Image
import components43k as c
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
    for prefix in ['QMP','PZLIVE02','PASS private']:
        assert len(rows(log,prefix))==expected,(case,prefix)
    assert all(row.startswith('tcg KVM enabled False TPM ') and "'tpm-tis'" in row and "'emulator'" in row for row in qmp)
    assert rows(log,'PASS private')==['RW/NX pages 392 user roots 2 no W+X']*expected
    assert rows(log,'ORDINARY')==(['0 0','1 1']+['1 0']*7 if case=='repair' else ['1 0']*boots)
    assert len(rows(log,'GUEST'))==len(rows(log,'RESULT'))==len(ops.split())
    for op,res,guest in zip(ops.split(),rows(log,'RESULT'),rows(log,'GUEST')):
        action,seq,status,p,r,box,spare,root,elapsed=res.split()
        tag,g,events=guest.split(' ',2)
        assert action==tag==op and seq==g and status=='ok' and spare=='0' and float(elapsed)>0
        gen=int(seq)+int(op in ('format','put'))
        assert un(root)==chain[gen] and ast.literal_eval(events)[-1]=='DONE'
        assert (int(p),int(r),int(box))=={'format':(165376,131584,0),'get':(0,0,4608),'list':(0,0,131584),
          'put':(197120,197120,0) if case=='edges' else (139776,139776,0) if case=='repair' and seq=='1' else (135680,135680,0)}[op]
    live=rows(log,'LIVE')
    assert [line.split()[0] for line in live]==mutations.split()
    times=[]
    indices={'latency':[2,3,4],'background':[2,3,4,6]}.get(case,range(end-len(live)+1,end+1))
    for seq,item in zip(indices,live,strict=True):
        _,index,root,elapsed=item.split()
        assert int(index)==seq and chain[seq]==un(root)
        assert math.isfinite(float(elapsed)) and float(elapsed)>0
        times.append(float(elapsed))
    for line in rows(log,'SCREEN'):
        name,k,mode,digest,tag,*rect=line.split()
        assert k=='2' and mode=='1' and tag=='damage' and len(rect)==4
        un(digest)
        if retained and case in ('flow','background'):
            with Image.open(HERE/(name+'.png')) as im:
                assert im.size==(1280,960) and c.sha(im.convert('RGB').tobytes())==digest
    if case=='flow':
        assert [x.split()[0] for x in rows(log,'SCREEN')]==['empty','large','tail','middle']
        data=bytearray(2097217)
        data[:4]=b'zero';data[-1]=65;data[1048576]=171
        assert [s.split()[-1] for s in rows(log,'ALLOC')][-2:]==[c.sha(data)]*2
        assert 'Save or Esc before moving' in log and 'Volume unmounted' in log and 'FILES ret,f7 14 (10, 0, 2097216' in log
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
        assert rows(log,'BOUND')==['4294967296 Invalid value','9999999999 Invalid value','4294967295 No free','67108865 No free']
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
    elif case in ('drill','demo'):
        root=chain[1]
        maximum=(n-33-112640-528)//8
        initial=[]
        for version,start,quota,size in [(2,0,16,0),(3,1,16,5),(4,1,maximum,5),(5,2,maximum,100663419)]:
            if version>3 and case=='drill':break
            pages=max(1,(size+4095)//4096)
            padded=digests(b'saved' if size else b'',size)[1]
            buf=bytearray(131584)
            struct.pack_into('<32s8sQII16sII',buf,0,root,b'PZFSI001',version,quota,pages,bytes.fromhex(pair),maximum,528)
            struct.pack_into('<IIII64s32s',buf,512,1,start,size,pages,b'test',padded)
            root=H(root+H(buf))
            if version in (3,5):initial.extend([root.hex()]*2)
        assert rows(log,'ROOT')==initial
        assert "b'Verified / Enter saves window' b'saved'" in log
        if case=='drill':
            assert rows(log,'REFUSED')==['FileExistsError']*2
        else:
            assert [r.split()[0] for r in rows(log,'SCREEN')]==['session']*4
            desk=rows(log,'DESK')
            keys='f9 v n t e s t ret ret s a v e d +ret wait f9 v ret f9 v g 5 1 3 8 6 ret s 1 0 0 6 6 3 4 1 9 +ret f10 g o wait f9 f9 v ret f7'
            assert [r.split()[0] for r in desk]==keys.split()
            assert desk[-10].startswith('+ret 21 ') and "b'100663419' 2 " in desk[-10]
            assert all(r.split()[1]=='3' and r.split()[-2]=='2' for r in desk[-9:-6])
            assert desk[-7].split()[-3]=="b'go'" and int(desk[-7].split()[-1])>int(desk[-10].split()[-1])
            assert desk[-6].startswith('wait 3 ') and desk[-6].endswith("b'Files finished / F9 for result' b'go' 3 24577")
            assert desk[-5].startswith('f9 12 (5, 0, 0, 51386, 24577, 3, 1, 100663419, 0)')
            assert "b'7361766564000000000000000000'" in desk[-2]
            assert desk[-1].startswith('f7 14 (5, 0, 100663360, 0, 0, 0, 0, 100663419, 59)')
            assert desk[-1].endswith("b'0000000000000000000000000000' 0 24577")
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
