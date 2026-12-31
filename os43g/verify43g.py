"""Check the retained VM observations independently of the launchers."""
import ast,hashlib,math,re
from components43g import HERE,RANGES,components
COUNT=dict(main=2,durable=2,power=13,deny=17,fault=10,drill=3,authority=5,boundary=7)
FRAME='7c971196bd5e45ea8ddc74096220565523ad7d26c2628984102847f6a0684b73'
ZERO='3b6a07d0d404fab4e23b6d34bc6696a6a312dd92821332385e5af7c01c421351'
NAMES=[k.upper() for k,_,_ in RANGES[1:-1]]
FULL=['TRUSTED','BLANK','STAGE','BOUND',*NAMES,'COMPARED','SPENT','PUBLISH','VERIFIED']
AGAIN=['TRUSTED','SEALED','VERIFIED']
LAST=['TRUSTED','SEALED','PUBLISH','VERIFIED']
RESUME=['TRUSTED','RESUME',*FULL[4:]]
CASES=dict(main=[FULL,[]],durable=[[]],power=[LAST,[]],deny=[FULL,AGAIN],
           fault=[RESUME,LAST,[]],drill=[FULL,AGAIN,[]],authority=[],boundary=[LAST,[]])

def rows(log,name):
    return [x[len(name)+1:] for x in log.splitlines() if x.startswith(name+' ')]
def h(data):return hashlib.sha256(data).digest()
def blob(hexstr):
    assert re.fullmatch('[0-9a-f]{64}',hexstr)
    return bytes.fromhex(hexstr)

def platform(log,name):
    assert not any(s in log for s in ['Traceback','AssertionError','STOP diagnostic','PZREL:FAIL'])
    q=rows(log,'QMP')
    assert len(q)==COUNT[name]
    for i,record in enumerate(q):
        prefix='tcg KVM enabled False TPM '
        assert record.startswith(prefix)
        device=ast.literal_eval(record[len(prefix):])
        if name=='deny' and i==6:assert device==[]
        else:
            model,=device
            assert model['model']=='tpm-tis' and model['options']['type']=='emulator'
    assert len(rows(log,'AUDIT'))==len(q)+(name=='drill')
    assert log.rstrip().splitlines()[-1].startswith('PASS ')
    expected={'boundary':4,'drill':2}.get(name,0)
    assert rows(log,'SELECT')==['BootNext 43A7 existing variables verified']*expected

def profile(log,name):
    seed,=rows(log,'SEED')
    signed,=rows(log,'SIGNED')
    base,=rows(log,'BASE')
    assert rows(log,'BLANK')==[ZERO+' key removed and three signatures verified']
    target,archive,anchor,cat=base.split()
    for item in base.split():blob(item)
    assert len({target,archive,ZERO})==3
    size,primary,n,spare,label,pin=signed.split()
    assert (size,n,label)==('10248','68104','pin')
    blob(primary);blob(spare)
    assert seed.split()==['1372168',seed.split()[1],'selector',size,primary,'anchor',anchor]
    assert h(bytes(32)+blob(pin)).hex()==anchor
    policies=rows(log,'POLICY')
    assert policies==[policies[0]]*(4 if name=='drill' else 1)
    eui,grant,ready,bound,spent=policies[0].split()
    assert int(eui)>>40==0x525400
    assert h(bytes(32)+blob(grant))==blob(ready)
    assert h(blob(ready)+h(b'PZ43G-BIND'+blob(grant)))==blob(bound)
    assert h(blob(bound)+h(b'PZ43G-SEAL'+blob(grant)))==blob(spent)
    phases=dict(ready=ready,bound=bound,spent=spent)
    if name=='ticket':
        other,g,r=rows(log,'DIFFERENT')[0].split()
        assert int(other)==int(eui)^1 and g!=grant and h(bytes(32)+blob(g))==blob(r)
        phases['foreign']=r
    order=dict(main=[],durable=['spent'],power=['ready']+9*['bound']+['spent'],
               deny=12*['ready']+2*['spent'],fault=3*['ready']+4*['bound'],drill=3*['spent'],
               catalog=3*['ready'],release=['ready'],ticket=['foreign'],
               boundary=['ready','bound','bound','spent','spent'])
    assert rows(log,'NV')==[phase+' '+phases[phase] for phase in order[name]]
    audits=rows(log,'AUDIT')
    data=[]
    for i,record in enumerate(audits):
        if (name,i) in [('catalog',2),('release',0)]:
            event,=rows(log,'ADVANCE')
            kind,old,digest,new=event.split()
            assert kind==name and old==(cat if name=='catalog' else anchor)
            assert h(b'R43G subsequent '+name.encode())==blob(digest)
            assert h(blob(old)+blob(digest))==blob(new)
            if name=='catalog':cat=new
            else:anchor=new
        disk,copy,a,c=record.split()
        blob(disk);blob(copy)
        assert (a,c)==(anchor,cat)
        assert (copy!=archive)==(name=='deny' and i in (11,12))
        data.append(disk)
    return target,data

def boots(log,name):
    cases=CASES[name]
    assert rows(log,'FRAME')==[FRAME]*len(cases)
    assert len(rows(log,'BOOT'))==len(rows(log,'PZLIVE02'))==len(cases)
    assert log.count('PASS private RW/NX pages 392 user roots 2 no W+X')==len(cases)
    assert log.count('PASS signed install refused and Goals live')==cases.count([])
    serial=[]
    for case,record in zip(cases,rows(log,'BOOT')):
        prefix,rest=record.split(' release ')
        mode,unit,elapsed=prefix.split()
        assert mode==str(int(bool(case))) and unit=='seconds' and math.isfinite(float(elapsed)) and float(elapsed)>0
        nums,events=rest.split(' events ')
        assert ast.literal_eval(events)==case
        total,ops=next((a,b) for seq,a,b in [(FULL,1623552,13),(RESUME,1623040,12),(LAST,512,1),
                                             (AGAIN,0,0),([],0,0)] if seq==case)
        assert ast.literal_eval(nums)==(total,ops,0,0)
        if not (name=='drill' and case):serial.append(case)
    assert len(rows(log,'SERIAL'))==len(serial)==log.count('PASS matching full disk and spent authorization')
    for case,raw in zip(serial,rows(log,'SERIAL')):
        lines=ast.literal_eval(raw).decode().splitlines()
        assert lines[:3]==[':0','PZREL:TARGET','PZ43:SECURE']
        assert lines[3:-4]==(['PZ43G:'+t for t in case] if case else ['PZ43:DEGRADED'])
        assert lines[-4:-1]==['PZREL:SUCCESS','PZREL:VERSION:1','Apps 0/2'] and 'resident ready' in lines[-1]

def checks(name,log):
    platform(log,name)
    boots(log,name)
    if name=='authority':
        parts=log.split('SEED ')
        assert len(parts)==4
        assert rows(log,'DENY')==[f'{s} ready [] 0' for s in ('missing-archive','namespace','stale-catalog','stale-release')]+['different-ticket foreign [] 0']
        for kind,part,count in zip(('catalog','release','ticket'),parts[1:],(3,1,1)):
            assert profile('SEED '+part,kind)[1]==[ZERO]*count
            assert 'PASS authority '+kind in part
        return
    final,disks=profile(log,name)
    if name in ('main','drill','durable'):assert disks==[final]*len(disks)
    if name=='drill':
        assert rows(log,'ACTION')==['prepare execute','prepare reject','recover reject','recover execute',
                                    'recover execute','boot execute']
        assert log.count('PASS complete replacement and spent authorization')==2
        assert 'PASS independent processes, no overwrite, changed archive refused, repeat recovery and cold start' in log
    if name=='durable':
        writes=[(100000,512),(100016,524288),(101040,524288),(102064,524288)]
        writes.extend((at,n*512) for _,at,n in RANGES[2:])
        assert rows(log,'BACKEND')==[f'(1623552, 11, 0) writes {writes} ordered {FULL}']
    if name=='power':
        assert disks[0]==ZERO and len(set(disks[:11]))==11 and final not in disks[:11] and disks[-2:]==[final]*2
        cuts=[]
        for i,(step,_,n) in enumerate(RANGES):
            prev=RANGES[i-1][2]*512 if i else 0
            dirty=min(n*512,524288)
            events=FULL[:3] if i==0 else FULL[:5] if i==1 else ['TRUSTED','RESUME',RANGES[i-1][0].upper(),step.upper()]
            if i==10:events=['TRUSTED','RESUME','PMBR','COMPARED','SPENT','PUBLISH']
            cuts.append(f'{step} {(prev+dirty,int(i>0),dirty)} {events}')
        assert rows(log,'CUT')==cuts
    if name=='deny':
        names='no-grant wrong-eui wrong-slot writable-archive extra setup no-tpm foreign-claim middle last inactive-bank archive-role archive-data spent-blank spent-partial'.split()
        denied=[]
        for i,tag in enumerate(names):
            phase='None' if not i else 'ready' if i<13 else 'spent'
            seq=['TRUSTED'] if i in (7,8,9,10,13,14) else []
            denied.append(f'{tag} {phase} {seq} 0')
        assert rows(log,'DENY')==denied and 'PASS original ticket cannot install a second blank disk' in log
        assert disks[:7]==[ZERO]*7 and disks[11:16]==[ZERO,ZERO,final,final,ZERO]
        assert len(set(disks[7:11]+[disks[-1],ZERO,final]))==7
    if name=='fault':
        assert rows(log,'ERROR')==[f'flush (512, 0, 512) {FULL[:3]}',f'readback (512, 1, 0) {FULL[:3]}']
        assert rows(log,'RESTAGE')==[f'(524800, 1, 524288) {FULL[:5]}']
        assert rows(log,'DENY')==[f"{s} ['TRUSTED'] 0" for s in ('incomplete-id ready','bound-blank bound','out-of-order bound','foreign-bank bound')]
        assert disks[0]==disks[4]==ZERO and disks[1]==disks[3]!=disks[2] and disks[-3:]==[final]*3
    if name=='boundary':
        assert rows(log,'WINDOW')==[f'ready (512, 1, 0) {FULL[:3]}',f'bound (1622528, 9, 0) {FULL[:2]+FULL[3:-4]}',
                                    f"spent (512, 0, 512) {['TRUSTED','RESUME','COMPARED','SPENT','PUBLISH']}"]
        assert rows(log,'DENY')==['unpublished bound [] 0','unpublished spent [] 0']
        assert disks[1:5]==4*[disks[1]] and len(set([ZERO,disks[0],disks[1],final]))==4 and disks[-2:]==[final]*2

def verify(root=HERE):
    if not __debug__:raise RuntimeError('enable assertions')
    files={name:(root/(name+'.log')).read_text() for name in COUNT}
    for name,log in files.items():
        checks(name,log)
        print('PASS',name,COUNT[name],'QMP sessions')
    assert len({r.split()[0] for log in files.values() for r in rows(log,'POLICY')})==10
    assert sum(len(rows(log,'DENY')) for log in files.values())==26
    print('PASS 59 sessions, 58 with vTPM, one intentional absence, 26 zero-write refusals and 15 desktop checks')
    return files

if __name__=='__main__':
    components()
    verify()
