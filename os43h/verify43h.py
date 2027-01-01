"""Independent offline checks for the signed capacity, NV values, GPT and VM logs."""
from pathlib import Path
import ast,hashlib,math,re,struct,uuid,zlib
HERE=Path(__file__).resolve().parent
SIZES=dict(minimum=131072,plusone=131073,odd=196613,large=2097152,eight=16777217,
           power=262151,deny=196613,storage=163847,drill=524288,binding=393216)
COUNT={k:3 for k in SIZES}
COUNT.update(power=13,deny=15,storage=6,binding=4)
FRAME='7c971196bd5e45ea8ddc74096220565523ad7d26c2628984102847f6a0684b73'
FULL='TRUSTED BLANK STAGE BOUND BANK FILES FAT2 FAT1 BACKUP VOLUME REAR FRONT PMBR COMPARED SPENT PUBLISH VERIFIED'.split()
SEALED='TRUSTED SEALED VERIFIED'.split()
LAST='TRUSTED SEALED PUBLISH VERIFIED'.split()
RETRY='TRUSTED RESUME FRONT PMBR COMPARED SPENT PUBLISH VERIFIED'.split()
CASES=dict(power=[LAST,[]],deny=[FULL],storage=[RETRY,[],[]],binding=[FULL,[]])

def rows(log,tag):return [line[len(tag)+1:] for line in log.splitlines() if line.startswith(tag+' ')]
def H(data):return hashlib.sha256(data).digest()
def raw(value,n=32):
    assert re.fullmatch('[a-f0-9]{%d}'%(n*2),value)
    return bytes.fromhex(value)
def gpt(n):
    guid=uuid.UUID(bytes=H(b'Project Zero deployment')[:16],version=4).bytes_le
    def crc(here,other,table):
        return zlib.crc32(struct.pack('<8sIIIIQQQQ16sQIII',b'EFI PART',65536,92,0,0,here,other,34,
                                      n-34,guid,table,128,128,51274439))
    return f'{n} {n-33} {n-1} {crc(1,n-1,2)} {crc(n-1,1,n-33)} 51274439'

def profile(log,n,order):
    profiles=rows(log,'PROFILE')
    assert len(set(profiles))==1
    size,eui,pair,pin,primary,anchor,catalog,archive,spare=profiles[0].split()
    seed,=rows(log,'SEED')
    signed,=rows(log,'SIGNED')
    assert int(size)==n and int(eui)>>40==0x525400
    assert signed.split()==['10248',primary,'69128',signed.split()[3],'key','removed']
    assert seed.split()==['1372168',seed.split()[1],'selector','10248',primary,'anchor',anchor]
    assert H(bytes(32)+raw(pin))==raw(anchor)
    root=bytes.fromhex('02010c00d041030a000000000101060000')
    path=root+bytes.fromhex('0b0317100001000000')+struct.pack('>Q',int(eui))+bytes.fromhex('7fff0400')
    source=root+bytes.fromhex('0c7fff0400')
    def grant(count):
        return H(b'PZ43H001'+raw(pair,16)+raw(pin)+raw(primary)+raw(catalog)+path+source+struct.pack('<IQ',512,count))
    ticket=grant(n)
    ready=H(bytes(32)+ticket)
    bound=H(ready+H(b'PZ43H-BIND'+ticket))
    spent=H(bound+H(b'PZ43H-SEAL'+ticket))
    assert rows(log,'POLICY')==[' '.join(x.hex() for x in (ticket,ready,bound,spent))]*len(profiles)
    values=dict(r=ready,b=bound,s=spent)
    if order=='f':
        other=grant(n+1)
        values['f']=H(bytes(32)+other)
        assert rows(log,'OTHER')==[f'{n+1} {other.hex()} {values["f"].hex()}']
    phases=dict(r='ready',b='bound',s='spent',f='foreign')
    assert rows(log,'NV')==[phases[v]+' '+values[v].hex() for v in order]
    raw(archive);raw(spare)
    audits=rows(log,'AUDIT')
    assert len(audits)==len(order)
    disks=[]
    for rec in audits:
        disk,copy,a,c=rec.split()
        assert (copy,a,c)==(archive,anchor,catalog)
        if disk!='sparse-no-blocks':raw(disk)
        disks.append(disk)
    first=rows(log,'BLANK')[0].split()
    assert first[0]==str(n)
    raw(first[1])
    return disks,first[1]

def boots(log,key):
    cases=CASES.get(key,[FULL,SEALED,[]])
    assert rows(log,'FRAME')==[FRAME]*len(cases)
    assert len(rows(log,'PZLIVE02'))==len(rows(log,'BOOT'))==len(cases)
    assert log.count('PASS private RW/NX pages 392 user roots 2 no W+X')==len(cases)
    assert log.count('PASS signed install refused and Goals live')==cases.count([])
    for record,case in zip(rows(log,'BOOT'),cases):
        mode,data=record.split(' release ')
        flag,unit,t=mode.split()
        assert flag==str(int(bool(case))) and unit=='seconds' and math.isfinite(float(t)) and float(t)>0
        nums,events=data.split(' events ')
        assert ast.literal_eval(events)==case
        total,ops=next((a,b) for seq,a,b in [(FULL,1623552,13),(SEALED,0,0),(LAST,512,1),
                                             (RETRY,17920,3),([],0,0)] if seq==case)
        assert ast.literal_eval(nums)==(total,ops,0,0)
    seqs=[[]] if key=='drill' else cases
    assert len(rows(log,'SERIAL'))==len(seqs)
    for case,record in zip(seqs,rows(log,'SERIAL')):
        lines=ast.literal_eval(record).decode().splitlines()
        assert lines[:3]==[':0','PZREL:TARGET','PZ43:SECURE']
        assert lines[3:-4]==(['PZ43H:'+t for t in case] if case else ['PZ43:DEGRADED'])
        assert lines[-4:-1]==['PZREL:SUCCESS','PZREL:VERSION:1','Apps 0/2'] and 'resident ready' in lines[-1]
    assert rows(log,'GPT')==[gpt(SIZES[key])]*(len(cases)+int(key in ('drill','storage')))

def requests(n):
    return [[(100000,512)],[(100016,524288),(101040,524288),(102064,524288)],[(3588,12288)],
            [(2834,512)],[(2080,512)],[(2054,1024)],[(2048,1024)],[(n-33,16896)],
            [(1,16896)],[(0,512)],[(100000,512)]]

def check(key,log):
    n=SIZES[key]
    assert not any(t in log for t in ['Traceback','AssertionError','STOP diagnostic','PZREL:FAIL'])
    assert log.rstrip().splitlines()[-1].startswith('PASS ')
    q=rows(log,'QMP')
    assert len(q)==COUNT[key] and len(rows(log,'AUDIT'))==COUNT[key]+(key=='drill')
    for line in q:
        tag='tcg KVM enabled False TPM '
        assert line.startswith(tag)
        dev,=ast.literal_eval(line[len(tag):])
        assert dev['model']=='tpm-tis' and dev['options']['type']=='emulator'
    selects={'power':12,'deny':15,'storage':4,'binding':1}.get(key,2)
    assert rows(log,'SELECT')==['BootNext 43A7 existing variables verified']*selects
    boots(log,key)
    if key=='power':
        disks,zero=profile(log,n,'r'+'b'*9+'sss')
        assert len(set(disks))==12 and disks[0]==zero and disks[-1]==disks[-2]
        names='stage bank files fat2 fat1 backup volume rear front pmbr publish'.split()
        ops=requests(n)
        cuts=[]
        for i,step in enumerate(names):
            prior=ops[i-1] if i else []
            dirty=ops[i][0][1]
            stats=(sum(b for _,b in prior)+dirty,int(i>0),dirty)
            seq=FULL[:3] if i==0 else FULL[:5] if i==1 else ['TRUSTED','RESUME',names[i-1].upper(),step.upper()]
            if i==10:seq='TRUSTED RESUME PMBR COMPARED SPENT PUBLISH'.split()
            cuts.append(f'{step} {stats} {prior+ops[i][:1]} {seq}')
        assert rows(log,'CUT')==cuts
    elif key=='storage':
        _,one,two=log.split('SEED ')
        d,z=profile('SEED '+one,n,'bbss')
        assert len(set([z]+d))==4 and d[-1]==d[-2]
        d,z=profile('SEED '+two,n,'ss')
        assert d[0]==d[1]!=z
        ops=requests(n)
        assert rows(log,'BACKEND')==[
            f'flush (1605632, 7, 16896) covered {n} writes {sum(ops[:8],[])} events {FULL[:11]}',
            f"readback (16896, 1, 0) covered {n} writes {ops[7]} events {['TRUSTED','RESUME','REAR']}",
            f'success (1623552, 11, 0) covered {n} writes {sum(ops,[])} events {FULL}']
    elif key=='deny':
        _,one,two=log.split('SEED ')
        d,z=profile('SEED '+one,n,'r'*12+'ss')
        assert d[0]=='sparse-no-blocks' and d[4:7]==[z]*3 and d[-1]==z
        assert len(set(d[7:]))==7
        assert profile('SEED '+two,n,'f')==([z],z)
        tags='high-alias one-less one-more archive-size other-eui other-ns writable-archive old-gpt tail-start last-gap rear-table last-sector'.split()
        sizes=[n+2**32,n-1,n+1,131072]+[n]*8
        expected=[]
        for i,tag in enumerate(tags):
            events=[] if i<7 else ['TRUSTED']
            expected.append(f'{tag} ready {sizes[i]} {events} 0')
        expected.extend([f"spent-blank spent {n} ['TRUSTED'] 0",f'other-ticket foreign {n} [] 0'])
        assert rows(log,'DENY')==expected
    elif key=='binding':
        d,z=profile(log,n,'ssss')
        assert len(set([z]+d))==4 and d[0]==d[-1]
        assert rows(log,'ORDINARY')==[f'grown {n+1} (0, 0, 0, 0)',f'stale-size-claim {n} (0, 0, 0, 0)']
    else:
        d,z=profile(log,n,'ssss' if key=='drill' else 'sss')
        assert len(set(d))==1 and d[0]!=z
        if key=='drill':
            assert len(rows(log,'PROFILE'))==4 and rows(log,'INITIAL')==[z]
            assert rows(log,'REFUSED')==['FileExistsError','changed recovery media','incorrect replacement size']
            assert rows(log,'ACTION')==['prepare execute','prepare reject','recover reject','recover reject',
                                         'recover execute','recover execute','boot execute']
            assert log.count('PASS complete replacement and spent authorization')==2
            assert log.rstrip().endswith('PASS independent processes and stable replacement '+d[0])
        else:assert log.rstrip().endswith('PASS independent NVMe cold boot '+str(n))

def verify(root=HERE):
    if not __debug__:raise RuntimeError('enable assertions')
    files={k:(root/(k+'.log')).read_text() for k in COUNT}
    for k,log in files.items():
        check(k,log)
        print('PASS',k,SIZES[k],'sectors',COUNT[k],'QMP sessions')
    assert len({v.split()[1] for log in files.values() for v in rows(log,'PROFILE')})==12
    assert sum(COUNT.values())==56 and len(set(SIZES.values()))==9
    assert sum(len(rows(log,'FRAME')) for log in files.values())==26
    assert sum(log.count('PASS signed install refused and Goals live') for log in files.values())==10
    print('PASS 56 TCG + vTPM sessions, 9 capacities, 26 desktop checks, 10 cold launches, 16 zero-write refusals')
    return files

if __name__=='__main__':
    from components43h import components
    components()
    verify()
