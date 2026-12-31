"""Rebuild direct images and reconcile the independent VM evidence."""
import ast
from verify import *
import migration,watchdog
if not __debug__:raise RuntimeError('Assertions must be enabled')
def rebuild(mod,modes):
    out={}
    for mode in modes:
        a,labels=image(mod,mode)
        assert (a,labels)==image(mod,mode)
        assert mod in a and labels['mp_stub_end']-labels['mp_stub']<=128
        out[mode]=sha(a)
        print('repeat',mode,len(a),out[mode])
    return out

def logs(path,n,modes,hashes,disk):
    text=(HERE/path).read_text()
    assert 'Traceback' not in text and 'timeout ' not in text
    runs=text.split('boot ')[1:]
    assert len(runs)==len(modes)
    for run,mode in zip(runs,modes):
        assert run.splitlines()[0]==f'{mode} {n} {hashes[mode]}'
        result=re.findall(r'^PASS (\w+) (\d+) (\d+) ([0-9a-f]{64}) ([0-9.]+)s$',run,re.M)
        assert len(result)==1 and result[0][:2]==(mode,str(n))
        if mode in disk:assert disk[mode]==result[0][3]
        x=re.search('^CPU switches/.+? mask (.+)$',run,re.M)
        cpu=ast.literal_eval(x[1])
        assert len(cpu)==n and '44 guard gaps, NX, no writable executable aliases' in run
        meta=re.search('^Epoch, tickets, queued tickets, peak simultaneous dispatch (.+)$',run,re.M)
        epoch,tickets,queued,peak=map(int,meta[1].split())
        assert (epoch==0)==(n==1) and queued<=tickets and 1<=peak<=n
        counters=re.search('^Physical frame map exact, .+resizes (.+)$',run,re.M)
        live,taken,returned,high,failed,resize=map(int,counters[1].split())
        assert live==taken-returned and live<=high<=434
        matches=re.search(r'^CPU loads, placements, transfers, cleared contexts, FX saves (\[.*?\]) (.+)$',run,re.M)
        loads=ast.literal_eval(matches[1])
        plans,moves,cleared,saves=map(int,matches[2].split())
        assert len(loads)==n and loads[0]>=2 and plans>=1
        assert saves<=sum(c[0] for c in cpu) and (cleared or saves==sum(c[0] for c in cpu))
        if mode in ('full','reuse','shrink'):
            assert (plans,moves,cleared)==dict(full=(15,0,0),reuse=(17,22 if n>1 else 0,1),shrink=(29,0,14))[mode]
            assert loads==([2]+[0]*(n-1) if mode=='shrink' else [16//n]*n)
            for i,(switches,irq,heap,roots,mask) in enumerate(cpu):
                slots=[0,1] if i==0 else []
                slots.extend(j for j in range(2,16) if j%n==i and j>=2*n)
                if i:slots.extend([i+1,i+n])
                # First 2*(n-1) apps fill APs twice before CPU 0 takes another.
                expected=sum(1<<j for j in slots)
                if mode=='reuse' and n>1:
                    for j in range(5,16):
                        if j-1 in slots:expected|=1<<j
                assert int(mask,16)==expected,(n,mode,slots,hex(expected),mask)
                assert switches>0 and (not i or roots>0)
            assert n==1 or peak>1
            if mode=='full':assert (live,taken,returned,resize)==(283,437,154,56)
            if mode=='shrink':assert (live,taken,returned)==(0,437,437)
            print(path,mode,'peak dispatch',peak,'queued',queued,'remote observations',sum(c[3] for c in cpu),'transfers',moves)
        if mode in ('revoke','watchdog'):
            assert (moves,cleared)==(1,1) and cpu[1][4]=='0xc' and cpu[2][4]=='0x8'
        if mode=='trio':
            assert (live,taken,returned,failed,resize)==(33,705,672,0,291)
            assert [c[2] for c in cpu]==[0,97,97,97] and peak>=2
            timers=ast.literal_eval(re.search('PASS R8-R15 and 96 heap cycles on APs 1-3, timer preemptions (.+)',run)[1])
            assert len(timers)==3 and min(timers)>0
        if mode=='watchdog':
            assert cpu[1][1]>=32 and 'PASS isolated AP budget stop after 32 preemptions' in run
        if mode=='move34':
            assert (live,taken,returned,failed,resize)==(33,312,279,0,112)
            assert (plans,moves,cleared)==(6,n,1) and peak>1 and sum(c[2] for c in cpu)==120
            z=re.search(r'PASS live migration, clean reuse, x87, MXCSR, 16 XMM registers, CPUID masks (.+) timer preemptions (.+)',run)
            assert ast.literal_eval(z[1])==((2,6,12) if n==4 else (2,2,3))
            pre=ast.literal_eval(z[2])
            assert len(pre)==3 and min(pre)>0
            print(path,'surviving context saves',saves,'timer preemptions',sum(pre),'transfers',moves)
    print(path,len(runs),'matched EFI and VM records')
    return len(runs)

def main():
    mod,ps=m.fixtures()
    modes='install pressure expand more last full reuse shrink fault'.split()
    parent=HERE.parent/'os33f'
    ref=(parent/'scaling.log').read_bytes()
    assert sha(ref)+'  scaling.log' in (parent/'SHA256SUMS').read_text()
    disk=dict(re.findall(r'^PASS (\w+) \{.*?\} ([a-f0-9]{64}) ',ref.decode(),re.M))
    assert list(disk)==modes
    hashes=rebuild(mod,f.MODES)
    count=sum(logs(f'cpu{n}.log',n,modes,hashes,disk) for n in [1,2,4,8])
    print(count,'PC results match R33-F disk hashes')
    lifecycle=(parent/'lifecycle.log').read_bytes()
    assert sha(lifecycle)+'  lifecycle.log' in (parent/'SHA256SUMS').read_text()
    previous=dict(re.findall(r'^PASS (\w+) \{.*?\} ([a-f0-9]{64}) ',lifecycle.decode(),re.M))
    phases=['install','rotate','revoke','revoked']
    assert all(mode in previous for mode in phases)
    count+=logs('authority.log',4,phases,hashes,previous)
    assert 'PASS live revocation on AP1, migrated survivor heartbeat' in (HERE/'authority.log').read_text()
    root,ps,names=migration.packages()
    tests=['seed34','move34']
    with patch.object(f,'manager',migration.manager):
        sh=rebuild(root,tests)
        for mode in tests:assert all(z not in image(root,mode)[0] for z in ps.values())
    first=(HERE/'move2.log').read_text()
    known=dict(re.findall(r'^PASS (seed34|move34) 2 \d+ ([a-f0-9]{64}) ',first,re.M))
    assert list(known)==tests
    for n in (2,4):count+=logs(f'move{n}.log',n,tests,sh,known)
    root,ps=watchdog.profiles()
    wh=rebuild(root,['seed','trio','watchdog'])
    count+=logs('watchdog.log',4,['seed','trio','watchdog'],wh,{})
    sys.path.insert(0,str(HERE.parent/'os31o'))
    import pci_q35
    with patch.object(f.k.discovery,'emit',pci_q35.emit):
        q35=rebuild(mod,['install'])
    enrolled=(HERE/'q35.log').read_text()
    assert 'PASS enrolled Q35/SMM' in enrolled and ' '+q35['install']+'\n' in enrolled
    signed=re.search('Disposable signed EFI SHA256 ([0-9a-f]{64})',enrolled)[1]
    count+=logs('q35.log',4,['install'],{'install':signed},disk)
    assert count==48
    print('PASS R34',count,'VM boots,',len(hashes)+len(sh)+len(wh)+len(q35),'repeatable unsigned EFI profiles')
if __name__=='__main__':main()
