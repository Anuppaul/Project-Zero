"""Rebuild direct images and reconcile the independent VM evidence."""
import ast
from check import *
import stress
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
        if mode in ('full','reuse','shrink'):
            for i,(switches,irq,heap,roots,mask) in enumerate(cpu):
                slots=[0,1] if i==0 else []
                slots.extend(j for j in range(2,16) if (j-1)%n==i)
                assert int(mask,16)==sum(1<<j for j in slots)
                assert switches>0 and heap>0 and (not i or roots>0)
            assert n==1 or peak>1
            if mode=='full':assert (live,taken,returned,resize)==(283,437,154,56)
            if mode=='shrink':assert (live,taken,returned)==(0,437,437)
            print(path,mode,'peak dispatch',peak,'queued',queued,'remote observations',sum(c[3] for c in cpu))
        if mode=='stress':
            assert (live,taken,returned,failed,resize)==(44,940,896,0,388)
            assert queued and peak>=2 and all(c[2]==97 for c in cpu)
            pre=ast.literal_eval(re.search('per-task timer preemptions (.+) GPR canaries and CPUID verified',run)[1])
            assert len(pre)==4 and min(pre)>0
        if mode=='watchdog':
            assert cpu[1][:2]==(32,32) and 'PASS isolated AP budget stop after 32 preemptions' in run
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
    assert 'PASS live revocation on AP1, AP2 survivor heartbeat' in (HERE/'authority.log').read_text()
    root,packages,names=stress.fixtures_for_stress()
    tests=['seed','stress','watchdog']
    sh=rebuild(root,tests)
    for x in tests:
        assert all(z not in image(root,x)[0] for z in packages.values())
    count+=logs('stress.log',4,tests,sh,{})
    sys.path.insert(0,str(HERE.parent/'os31o'))
    import pci_q35
    with patch.object(f.k.discovery,'emit',pci_q35.emit):
        q35=rebuild(mod,['install'])
    enrolled=(HERE/'q35.log').read_text()
    assert 'PASS enrolled Q35/SMM' in enrolled and ' '+q35['install']+'\n' in enrolled
    signed=re.search('Disposable signed EFI SHA256 ([0-9a-f]{64})',enrolled)[1]
    count+=logs('q35.log',4,['install'],{'install':signed},disk)
    print('PASS R33-G',count,'VM boots,',len(hashes)+len(sh)+len(q35),'repeatable unsigned EFI profiles')
if __name__=='__main__':main()
