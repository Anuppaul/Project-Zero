"""Rebuild EFI profiles and reconcile all published guest, disk and pixel observations."""
from workloads import *
from reference import Model,Image
import re,statistics
import q35
H=z.HERE
def load(path):
    data=(H/path).read_text()
    assert 'timeout' not in data and 'Traceback' not in data
    return data
def rebuild(mod,mode,fault=False):
    raw,labels=z.image(mod,mode,fault)
    assert z.image(mod,mode,fault)==(raw,labels)
    size=len(raw);digest=t.sha(raw)
    print('repeat',mode,fault,size,digest)
    return digest
def reconcile():
    mod,ps=packages()
    profile_hash=rebuild(mod,'catalog35')
    normal=rebuild(mod,'desktop35')
    crash=rebuild(mod,'desktop35',True)
    burst=rebuild(mod,'desktop35','burst')
    assert len({normal,crash,burst})==3
    disk,_,_,_=m.expected(medium('catalog35',ps),ps,m.TX['catalog35'],mod)
    desktop=medium('desktop35',ps,disk)
    print('desktop media',t.sha(desktop))
    for n in (1,2,4,8):
        fault=n in (2,4)
        data=load(f'cpu{n}.log')
        assert f'boot catalog35 {n} {profile_hash}\n' in data
        assert f'PASS catalog35 {n} 4 {t.sha(disk)} ' in data
        assert f'desktop35 {n} fault {fault} 1188864 {crash if fault else normal}\n' in data
        assert f'PASS desktop35 {n} fault {fault} unchanged disk and TPM {t.sha(desktop)}' in data
        assert data.count('44 guard gaps, NX, no writable executable aliases')==2
        assert 'PASS pinned service mappings' in data
        end='d' if n<4 else 'x'
        assert f'PASS 19 exact frames, 14 targeted key deliveries, 2 restarts, service faults {2*int(fault)} client ending {end}' in data
        model=Model()
        events=('initial a tab b right down equal left up minus c e f12 right tab a f12 '+end+' esc').split()
        frames=[line.split() for line in data.splitlines() if line.startswith('frame ')]
        assert [r[1] for r in frames]==events
        pixels=[];times=[]
        for index,r in enumerate(frames):
            if index:
                model.step(r[1])
                assert int(r[3])==(model.order[-1] if model.order else 0)
                pixels.append(int(r[5]));times.append(float(r[7]))
            assert t.sha(model.image().tobytes())==r[-1]
            if index in (0,2,16):
                with Image.open(H/(r[1]+'.png')) as im:assert t.sha(im.convert('RGB').tobytes())==r[-1]
        assert pixels[0]==2464 and pixels[2]==2664 and pixels[10]==144
        assert pixels.count(307200)==2 and max(pixels)==307200
        print('PASS',n,'CPUs, 19 full pixel hashes, 18 presentations, pixels',sum(pixels),'median observation ms',round(statistics.median(times),2))
    data=load('repeat.log')
    assert data.count(f'boot catalog35 8 {profile_hash}\n')==3
    assert data.count(f'PASS catalog35 8 4 {t.sha(disk)} ')==3
    assert 'PASS three clean 8-vCPU catalog imports' in data
    failure=(H/'parallel-attempt.log').read_text()
    assert f'boot catalog35 8 {profile_hash}' in failure and 'RuntimeError: catalog35' in failure
    print('Recorded separately: 1 failed 8-CPU catalog attempt. Three fresh repeats matched.')
    data=load('burst.log')
    assert f'boot catalog35 4 {profile_hash}\n' in data and f'PASS catalog35 4 4 {t.sha(disk)} ' in data
    assert f'desktop35 4 fault burst 1188864 {burst}' in data
    assert 'PASS three #UD faults, two automatic restarts, parked state 5, blank scanout, no hidden key delivery, surviving apps advanced' in data
    assert 'PASS rearmed by F12, identical scanout '+t.sha(Model().image().tobytes()) in data
    assert f'PASS desktop35 4 fault burst unchanged disk and TPM {t.sha(desktop)}' in data
    mod,ps=m.fixtures()
    data=load('regression.log')
    modes='install pressure expand more last full reuse shrink fault'.split()
    assert re.findall(r'^boot (\w+) ',data,re.M)==modes
    disk=None
    for mode in modes:
        digest=rebuild(mod,mode)
        assert f'boot {mode} 4 {digest}\n' in data
        disk,_,_,_=m.expected(medium(mode,ps,disk),ps,m.TX.get(mode,[]),mod)
        gen,_=m.snapshot(disk)
        assert f'PASS {mode} 4 {gen} {t.sha(disk)} ' in data
        if mode=='install':install=t.sha(disk)
    assert data.count('44 guard gaps, NX, no writable executable aliases')==9
    with patch.object(f.k.discovery,'emit',q35.pci_q35.emit):enrolled=rebuild(mod,'install')
    data=load('enrolled.log')
    sig=re.search('Disposable signed EFI SHA256 ([a-f0-9]{64})',data)[1]
    assert 'Q35 raw EFI 1188864 '+enrolled in data and 'boot install 4 '+sig in data
    assert 'PASS enrolled Q35/SMM' in data and 'PASS install 4 4 '+install in data
    print('Verified 23 successful VM boots, 76 scripted frames plus 3 burst checks, 11 restarts, 7 compositor faults, 14 repeatable unsigned profiles')
if __name__=='__main__':reconcile()
