"""Reproduce the code bytes, correlate disk, executable and NV observations."""
import re,hashlib,statistics
import native43b as n

def read(file):
    data=file.read_text()
    assert 'Traceback' not in data and 'AssertionError' not in data
    return data

def topology(log):
    rows=re.findall('^QMP (.*)$',log,re.M)
    assert all(r.startswith('tcg KVM enabled False TPM ') for r in rows)
    return ['none' if row.endswith('TPM []') else re.search("'model': 'tpm-(tis|crb)'",row)[1] for row in rows]

def counters():
    for model,file in [('tis',n.ROOT/'os31o/tpm_vm_check.log'),('crb',n.HERE/'crb.log')]:
        log=read(file)
        assert topology(log)==['none']+[model]*8
        lines=re.findall(r'^(\w+) TPM (True|False) receipt \((\d), (\d)\)$',log,re.M)
        assert [r[0] for r in lines]=='read read define increment read increment read define read'.split()
        assert [r[1] for r in lines]==['False']+['True']*8
        assert [r[2]+r[3] for r in lines]=='10 10 00 00 01 00 02 10 02'.split()
        assert 'PASS tpm-'+model+' tcg' in log
        print('PASS',model,len(lines),'cold starts and NV receipts')

def policy(log):
    snapshots=re.findall(r'^PASS (.+) NV (None|[123]) target ([0-9a-f]{64}) seconds ([0-9.]+)$',log,re.M)
    assert len(snapshots)==17
    assert [s[0] for s in snapshots]==re.findall('^START (.+)$',log,re.M)
    assert [s[1] for s in snapshots]=='None None None 1 1 1 1 2 2 2 3 3 3 3 3 None 3'.split()
    # Full disk digests must identify precisely six distinct states.
    # Blank, A, staged B rights, installed B, revoked A, corrupted policy.
    groups=[(0,1,2),(3,8),(4,5,6,7),(9,12),(10,11,13,15,16),(14,)]
    assert all(len({snapshots[i][2] for i in group})==1 for group in groups)
    assert len({s[2] for s in snapshots})==len(groups)
    assert topology(log)==['none']+['tis']*10+['crb']+['tis']*7
    phases=re.findall(r'^NATIVE phase (\d) checks (\d)',log,re.M)
    assert [(int(p),int(k)) for p,k in phases]==[(1,0),(3,0),(3,0),(4,3),(4,4),(4,1),(4,5),
        (4,1),(4,1),(4,4),(4,1),(4,1),(4,1),(0,0),(3,0)]
    assert log.count('actual VGA application summary and all 307200 pixels')==2
    assert log.count('actual SDK apps and live COM1')==2
    assert 'PASS signed TCG2 transactions 17 cases' in log
    timings=[float(row[3]) for row in snapshots]
    assert min(timings)>0
    print('PASS signed policy, 17 boots plus 2 provisioning boots, 6 disk states, 2 cuts, 2 SDK checks, median case s',statistics.median(timings))
    return snapshots[0][2]

def resident(log):
    assert topology(log)==['tis']*4+['none']+['tis']*3
    for marker in ['failed ATA flush','fresh boot retried','signed selector refused SetupMode',
                   'OVMF Secure Boot','no TPM, no writes','replay of both complete seed disks rejected',
                   'current archive alone restored','R43 desktop fixture']:
        assert 'PASS '+marker in log
    rows=re.findall(r'^DECODE gen (\d) app (\w+) references 6118 noncanonical displacements \d+ slot (\w+) anchor (\w+)',log,re.M)
    assert len(rows)==2
    prev=bytes(32)
    for idx,(gen,app,slot,anchor) in enumerate(rows):
        assert int(gen)==idx and int(app,16)==idx*0x5601
        prev=hashlib.sha256(prev+bytes.fromhex(slot)).digest()
        assert prev.hex()==anchor
    print('PASS R43 release digest chain, signed repair and cold replay')

def main():
    assert n.component()[0]==(n.HERE/'counter.bin').read_bytes()
    config=read(n.HERE/'config.log')
    assert 'Path socket failed:' in config and 'PASS 3 socketpair cycles' in config
    assert 'PASS strict KVM refused' in config and 'Selected tcg' in config
    assert 'PASS 190 native CPU cases' in read(n.HERE/'regression.log')
    old=read(n.HERE/'com2.log')
    assert old.count('full target exact')==14 and 'PASS COM2 lab only' in old
    counters()
    assert policy(read(n.HERE/'first-policy.log'))!=policy(read(n.HERE/'policy.log'))
    for file in ('first-resident.log','resident.log'):resident(read(n.HERE/file))
    print('PASS saved QEMU/TCG evidence and guarded counter bytes')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    main()
