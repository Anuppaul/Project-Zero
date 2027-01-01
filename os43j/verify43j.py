"""Check linked guest regions, VM receipts, TPM transitions and the retained scanouts."""
import sys,struct,statistics,math,re,ast
from pathlib import Path
from functools import lru_cache
from PIL import Image
import components43j as c
from verify43i import H,un,rows,single,roots
HERE=c.HERE
# sectors, ordinary boots, maintenance sequence, last audited generation, desktop mutations
CASES={'flow':(196613,2,'format',10,'grow '+'put '*6+'rename delete'),
       'limit':(393221,2,'format get',9,'grow '+'put '*7),
       'edges':(135169,1,'format put list',13,'delete '+'put '*7+'delete put rename'),
       'repair':(163847,9,'format put put get',4,'rename'),
       'power':(147457,8,'format put',3,''),
       'timeout':(147457,1,'format put',2,''),
       'drill':(196613,2,'format',1,'')}
@lru_cache(None)
def identity(n,eui,pair):
    img,l,size=c.build(n,eui,pair)
    volume,shell,_=c.inspect(img,l,size)
    assert shell==(HERE/'shell.bin').read_bytes()
    return l,f'{n} {len(img)} {len(volume)} {c.sha(volume)}',f"{l['desktop_code']} {size} {c.sha(shell)}"
def verify(case,log):
    n,boots,ops,end,mutations=CASES[case]
    assert log.splitlines()[-1].startswith('PASS ') and 'Traceback' not in log
    size,eui,pair,*_=single(log,'PROFILE').split()
    assert int(size)==n
    l,driver,manager=identity(n,int(eui),bytes.fromhex(pair))
    assert single(log,'RESIDENT')==driver and single(log,'DESKTOP')==manager
    chain=roots(log,n,'resident')
    assert len(chain)==end+1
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
    for seq,item in enumerate(live,end-len(live)+1):
        _,index,root,elapsed=item.split()
        assert int(index)==seq and chain[seq]==un(root)
        assert math.isfinite(float(elapsed)) and float(elapsed)>0
        times.append(float(elapsed))
    for line in rows(log,'SCREEN'):
        name,k,mode,digest,tag,*rect=line.split()
        assert k=='2' and mode=='1' and tag=='damage' and len(rect)==4
        un(digest)
        if case=='flow':
            with Image.open(HERE/(name+'.png')) as im:
                assert im.size==(1280,960) and c.sha(im.convert('RGB').tobytes())==digest
    if case=='flow':
        assert [x.split()[0] for x in rows(log,'SCREEN')]==['empty','large','tail','middle']
        data=bytearray(2097217)
        data[:4]=b'zero';data[-1]=65;data[1048576]=171
        assert [s.split()[-1] for s in rows(log,'ALLOC')][-2:]==[c.sha(data)]*2
        assert 'Save or Esc before moving' in log and 'Volume unmounted' in log and 'FILES ret,f7 14 (10, 0, 2097216' in log
    elif case=='limit':
        assert single(log,'MAXFILE')=='67108864 dda28f2045ff589472b801d6ad22363b916c4c72567ca43aea8448a23bba1618'
        assert [int(r.split()[4]) for r in rows(log,'ALLOC')]==[0,2,67108864,67108864,1,2,0]
        assert '67108800' in log and "b'C300'" in log and 'Invalid name or request' in log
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
        value,elapsed=single(log,'QUARANTINE').split()
        assert value=='0x80000009' and float(elapsed)>0 and "b'persisted'" in log
    elif case=='drill':
        root=chain[1]
        for version,data in [(2,b''),(3,b'saved')]:
            buf=bytearray(131584)
            struct.pack_into('<32s8sQII16sII',buf,0,root,b'PZFSI001',version,16,1,bytes.fromhex(pair),10426,528)
            struct.pack_into('<IIII64s32s',buf,512,1,version-2,len(data),1,b'test',H(data.ljust(4096,b'\0')))
            root=H(root+H(buf))
        assert rows(log,'ROOT')==[root.hex()]*2 and rows(log,'REFUSED')==['FileExistsError']*2
        assert "b'Verified / Enter saves window' b'saved'" in log
    return expected,boots,times
def main(folder):
    c.export(False)
    vms=ordinary=0
    samples=[]
    for case in CASES:
        data=(folder/(case+'.log')).read_text()
        count,os_boot,durations=verify(case,data)
        print('PASS',case,'VMs',count,'ordinary',os_boot,'timed commits',len(durations))
        vms+=count;ordinary+=os_boot;samples+=durations
    print('TOTAL',vms,'ordinary',ordinary,'timed',len(samples),'median_s',statistics.median(samples),'max_s',max(samples))
if __name__=='__main__':
    if not __debug__:raise SystemExit('assertions required')
    main(Path(sys.argv[1]) if len(sys.argv)>1 else HERE)
