"""Offline byte, receipt, publication, journal and report verification."""
import ast,hashlib,json,re,struct,shutil,tempfile
from pathlib import Path
from check_report43d import check
from unittest.mock import patch
from components43d import components,code
from lab43d import options
import verify43c as prior
from journal43d import verify,Incomplete,DAY

HERE=code.HERE
def sha(name):return hashlib.sha256((HERE/name).read_bytes()).hexdigest()
def read(name):return (HERE/name).read_text()
def report(name):return json.loads(read(name+'.json'))

def platform_checks():
    for name in ('pc','q35'):
        args=['qemu','-machine',name+',accel=tcg','-cpu','qemu64,+nx,+aes,+rdrand',
              '-d','int','-D','exceptions.log']
        assert options(args,'tcg')==args[:5]
        assert options(args,'kvm')==['qemu','-machine',name+',accel=kvm','-cpu','host,+nx,+aes,+rdrand']
        assert 'BLOCKED '+name+' kvm' in read('kvm.log')
        assert 'PASS '+name+' tcg' in read('tcg.log')
    prior.read('tcg',2)
    blocked=report('blocked')
    assert blocked['status']=='BLOCKED' and blocked['accel']=='kvm' and blocked['worker_exit']==2
    assert not blocked['kvm_24h_verified'] and blocked['requested_seconds']==DAY
    assert blocked['worker.log_sha256']==sha('blocked.log') and 'BLOCKED pc kvm' in read('blocked.log')
    assert 'KVM device False read-write False' in read('kvm.log')
    print('PASS explicit TCG device probes and accurate KVM refusal on this host')

def timeout(meta):
    log=prior.read('retry',6)
    cases=['eio','slow','wrap','timeout','retry','clean']
    rows=re.findall(r'^CASE (\w+) record (\w+) flush_s ([\d.]+) primary (\([\d, ]+\)) failed (\d) mirror \(0, 0, 0\)$',log,re.M)
    samples=re.findall(r'^NATIVE (\w+) return (\w+) status (\w+) ticks (\d+) wraps (\d+) reason (\d+) timer 0xb008$',log,re.M)
    assert [r[0] for r in rows]==[r[0] for r in samples]==cases
    for (name,record,elapsed,stats,eio),(_,ret,status,ticks,wraps,reason) in zip(rows,samples):
        magic,x,y,z=struct.unpack('<8sQQQ',bytes.fromhex(record))
        live=name not in ('eio','timeout')
        assert magic==(b'PZLIVE02' if live else b'PZFAIL02')
        if not live:assert x==0x8000000000000015 and y==1
        assert int(eio)==int(name=='eio')
        expected=(0,0,0) if name=='clean' else ((1572864,1,0) if live else (1572864,0,1572864))
        assert ast.literal_eval(stats)==expected
        assert int(ret,16)==meta['rvas']['disk42_complete']+13
        assert int(reason)==dict(eio=2,timeout=3).get(name,0)
        assert int(status,16)==dict(eio=0x41,timeout=0xc0).get(name,0x50)
        assert (int(ticks)>=meta['budget_ticks'])==(name=='timeout')
        if name in ('wrap','timeout'):assert int(wraps)>0
        if name in ('slow','wrap','timeout'):
            assert float(elapsed)>=dict(slow=2,wrap=5.25,timeout=7.9)[name]
        assert 'PASS '+name+' cold media, release and catalog TPM indices' in log
    clocks=prior.read('clock',2)
    for name,n in [('wrong-base',1),('frozen',4)]:
        assert f'PASS synthetic {name} reason {n} no release or TPM change' in clocks
    assert 'PASS fresh boot retried' in prior.read('barrier',2)
    print('PASS six ATA waits, two clock faults and recovery barrier')

def late(meta):
    timings={}
    for name,template in [('old',report('../os43c/components')),('late',meta)]:
        log=prior.read(name,4)
        groups=log.split('PASS late flush ')
        assert len(groups)==3
        for i,role in enumerate([1,0]):
            part=groups[i]
            assert groups[i+1].startswith(f'{role} unpublished after cut, explicit install once, both media and TPM')
            before=ast.literal_eval(re.search(f'PENDING {role} before (.+) stage 9',part)[1])
            retry=re.search(f'RETRY {role} after (.+) seconds ([0-9.]+) stage 3',part)
            after=ast.literal_eval(retry[1])
            timings[name,role]=float(retry[2])
            assert before[:2]==(b'ATAC',role) and before[3]==0xc0 and before[5]>=template['budget_ticks']
            assert before[7:]==(3,0xb008,0)
            if name=='late':
                assert after==before[:-1]+(1,) and timings[name,role]<timings['old',role]
            else:assert after[2]!=before[2] and after[7]==3 and after[5]>=template['budget_ticks']
            assert re.findall('PZLIVE02 boot (.)',part)==list('001') and 'PASS F8 activated goals036' in part
            pairs=re.findall(r'DECODE gen 0 .*\nDECODE gen 1 .*',part)
            assert len(pairs)==3 and len(set(pairs))==1 and len(prior.chain(template,pairs[0]))==2
    print('PASS both delayed FLUSH workloads, seconds',timings)

def workload(name,minimum,summary=None):
    lines=(HERE/(name+'.journal')).read_bytes().splitlines(keepends=True)
    result=verify(lines,'tcg',minimum)
    assert result['status']=='SHORT'
    log=prior.read(name,result['samples']+2)
    assert log.count('PZLIVE02 boot')==1 and log.count('PASS private RW/NX pages 392 user roots 3 no W+X')==2
    assert 'SEED 1370624 '+result['efi'] in log and 'PASS tcg uninterrupted seconds' in log
    assert re.findall(r'^RECORD \w+ \d+ \d+ \d+ (\w+)$',log,re.M)==[line.split()[0].decode() for line in lines]
    if summary:
        saved=report(summary)
        assert saved['measurement']==result and saved['status']=='COMPLETE_SHORT'
        assert not saved['kvm_24h_verified'] and saved['worker_exit']==0
        assert saved['requested_seconds']==minimum and saved['cpus']==result['cpus']
        assert saved['worker.log_sha256']==sha(name+'.log') and saved['run.journal_sha256']==sha(name+'.journal')
        assert result['chain'] in read(summary+'.md')
        with tempfile.TemporaryDirectory() as directory:
            folder=Path(directory)
            for source,target in [(summary+'.md','report.md'),(summary+'.json','report.json'),
                                  (name+'.log','worker.log'),(name+'.journal','run.journal')]:
                shutil.copyfile(HERE/source,folder/target)
            assert check(folder,'tcg',minimum)==result
            for field in ('report.md','report.json','worker.log','run.journal'):
                path=folder/field
                original=path.read_bytes()
                path.write_bytes(original[:12])
                try:check(folder,'tcg',minimum)
                except ValueError:pass
                else:raise AssertionError('accepted truncated '+field)
                path.write_bytes(original)
    print('PASS',name,result['cpus'],'vCPUs',result['elapsed'],'seconds',result['edits'],'edits')
    return lines

def negative(lines):
    def reject(data,accel='tcg',minimum=180,error=ValueError):
        try:verify(data,accel,minimum)
        except error:return
        raise AssertionError('accepted invalid evidence')
    reject(lines,'kvm')
    reject(lines,minimum=DAY)
    reject(lines[:-1],error=Incomplete)
    assert verify(lines[:-1],'tcg',180,True)['status']=='INCOMPLETE'
    reject(lines[:-1]+[lines[-1][:-1]])
    reject(lines+lines)
    reject([lines[0].replace(b'seed',b'feed')]+lines[1:])
    # Recompute valid digests after semantic changes. A chain alone is insufficient.
    for fault in ('pid','revived','sleep','gap','heartbeat','disk','tpm','screen','missing','receipt','cpu','edit'):
        rows=[json.loads(line.split(b' ',1)[1]) for line in lines]
        sample=rows[2]
        if fault=='pid':sample['resources']['qemu']['pid']+=1
        if fault=='revived':sample['resources']['swtpm']['start']+=1
        if fault=='sleep':sample['resources']['sleep_ns']+=2*10**9
        if fault=='gap':sample['elapsed_ns']=90*10**9
        if fault=='heartbeat':sample['beat']=rows[1]['beat']
        if fault=='disk':rows[-1]['disks'].reverse()
        if fault=='tpm':rows[-1]['release']='00'*32
        if fault=='screen':rows[-1]['screen']='00'*32
        if fault=='missing':del rows[2]
        if fault=='receipt':rows[1]['receipt']='00'*32
        if fault=='cpu':sample['resources']['observer']['cpu_ns']=0
        if fault=='edit':sample['edits']+=1
        chain=bytes(32)
        modified=[]
        for row in rows:
            raw=json.dumps(row,separators=(',',':'),sort_keys=True).encode()
            chain=hashlib.sha256(chain+raw).digest()
            modified.append(chain.hex().encode()+b' '+raw+b'\n')
        reject(modified)
    assert 'RECORD end' not in read('interrupted.log') and '451419266189' in read('interrupted.log')
    print('PASS 18 negative controls, interrupted run excluded')

def catalog(meta):
    observed=read('catalog-failure.log')
    assert 'manager stopped before completion' in observed and 'RECORD failed' in observed
    def records(log):
        return [ast.literal_eval(x) for x in re.findall(r'^block status (.+)$',log,re.M)]
    initial,=records(observed)
    assert initial[1]==4 and initial[5:7]==(441,11) and initial[10:]==(208,2**64-110,3,951,0,1)
    for name in ('catalog','sector'):
        log=prior.read(name,3)
        boots=re.findall(r'^boot catalog36 1 (\w+)$',log,re.M)
        assert len(boots)==3 and boots[0] in observed and boots[1:]==[meta['catalog_efi_sha256']]*2
        old,new=records(log)
        assert old[:9]+old[10:]==new[:9]+new[10:]
        assert old[1]==4 and old[10]&128 and old[11]==2**64-110
        rows=re.findall(r'^TIMEOUT (\w+) elapsed ([.0-9]+) status (0x\w+) result -110 polls (\d+)$',log,re.M)
        assert [r[0] for r in rows]==['legacy','timeout'] and float(rows[0][1])<float(rows[1][1])
        assert float(rows[1][1])>=7.9
        for row,data in zip(rows,(old,new)):
            assert int(row[2],16)==data[10] and int(row[3])==data[9]
        assert 'PASS slow catalog survived delay across clock rollover (253440, 18, 0)' in log
        if name=='sector':
            assert log.count('WRITE 951 bytes 512 prior (225792, 11, 58880)')==3
            assert initial[:9]+initial[10:]==old[:9]+old[10:]
            assert log.count('write fault latched at 951, prior catalog and TPM at 3')==2
        else:
            assert old[6]==0 and log.count('fault latched, no durable writes, TPM unchanged')==2
    print('PASS original catalog failure, sector 951 and first FLUSH delayed and withheld')

def final_evidence(meta):
    for name in ('cpu2','cpu4','power','inflight','late','clock','barrier','retry','media',
                 'cache','secure-cache','signed','errors','replay','short','single'):
        log=read(name+'.log')
        boots=re.findall(r'^boot catalog36 \d+ (\w+)$',log,re.M)
        assert boots and set(boots)=={meta['catalog_efi_sha256']},name
        if name not in ('late','media','short','single'):
            case='generations' if name.startswith('cpu') else name
            assert log.strip().endswith('COMPLETE '+case+' tcg'),name
    assert 'PASS cancelled live TCG workload, FAILED report, exit 2, no VM files left' in read('interrupt.log')
    assert 'REJECT' in read('interrupt.log')
    print('PASS final catalog image in all workload logs and cancellation control')

def main():
    if not __debug__:raise RuntimeError('enable assertions')
    meta=components()
    # Apply the historical publication oracle to fresh R43-D evidence only.
    with patch.object(prior.code,'HERE',HERE):
        platform_checks()
        timeout(meta)
        catalog(meta)
        late(meta)
        prior.recovery(meta)
        negative(workload('short',180,'report'))
        workload('single',300,'single')
        final_evidence(meta)
        assert report('single')['inputs_sha256']==report('blocked')['inputs_sha256']
if __name__=='__main__':main()
