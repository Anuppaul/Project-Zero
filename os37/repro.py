"""Replay R37 placement, signatures, PZFS updates and display evidence offline."""
from lab37 import *
from check37 import Trial
import re

def read(name):
    data=(H/(name+'.log')).read_text()
    assert 'Traceback' not in data and 'timeout' not in data
    return data

def binaries():
    for name,payload in [('shell.bin',w.shell37.body(f.k.Bytes)),
                         ('compositor.bin',w.overlay37.worker(f.k.Bytes))]:
        path=H/name
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(payload)
        assert payload==path.read_bytes()
        print(name,len(payload),t.sha(payload))

def replay():
    mod,ps=packages()
    binaries()
    profiles={}
    for mode,fault in [('catalog36',False),(w.MODE,False),(w.MODE,True)]:
        efi,labels=w.image(mod,mode,fault)
        assert w.image(mod,mode,fault)==(efi,labels)
        profiles[mode,fault]=t.sha(efi)
        print(mode,'fault',fault,len(efi),t.sha(efi))
    installed,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    work=desktop_media(installed)
    disk=Trial(None,None,None,ps,work,False,False)
    expected={9:t.sha(work)}
    for i,r in [(7,(1,4,b'lab',b'')),(8,(2,7,b'log',b'')),(8,(2,7,b'log',b'zero')),
                (8,(2,7,b'logs',b'zero')),(6,None)]:
        disk.commit(i,r)
        expected[disk.gen]=t.sha(disk.raw)
    print('PZFS generations and drive digests',expected)
    common=None
    for n in (1,2,4,8):
        log=read('cpu'+str(n))
        fault=n in (2,4)
        assert f'boot catalog36 {n} '+profiles['catalog36',False] in log
        assert f'PASS catalog36 {n} 4 {t.sha(installed)} ' in log
        for gen,exception in [(9,fault),(14,False)]:
            assert f'session37 {n} fault {exception} {len(efi)} {profiles[w.MODE,exception]} input {expected[gen]}' in log
        assert f'PASS session37 {n} fault {fault} unchanged catalog and TPM, total frames 100' in log
        assert 'PASS shell workflow 93 frames' in log
        assert f'PASS cold reboot disk {expected[14]} generation 14 7 frames' in log
        assert log.count('44 guard gaps, NX, no writable executable aliases')==3
        assert log.count('restricted capability 27862 '+t.sha((H/'shell.bin').read_bytes()))==3
        observations=re.findall('^PZFS ([0-9]+) ([0-9a-f]{64})$',log,re.M)
        assert observations==[(str(k),expected[k]) for k in (9,9,9,9,10,11,12,12,12,13,13,14,14,14)]
        vga=[x.split() for x in log.splitlines() if x.startswith('VGA ')]
        assert [int(x[1]) for x in vga]==list(range(1,94))+list(range(1,8))
        frames=[(x[2],x[4],x[-1]) for x in vga]
        assert frames[74][-1]==frames[75][-1] and frames[75][0]=='f12'
        assert frames[93]==frames[0]
        if common is None:common=frames
        assert common==frames
        print('PASS',n,'vCPU',len(frames),'frames',len(observations),'drive comparisons')
    for name,i in dict(launcher=1,desktop=9,tasks=10,capacity=20,files=61,search=74,
                       recovered=76,inbox=84,reboot=100).items():
        with Image.open(H/(name+'.png')) as im:
            assert im.size==(640,480) and t.sha(im.convert('RGB').tobytes())==common[i-1][-1],name
    extra=read('isolation')
    assert 'PASS R37 modal isolation 25 frames, 8 client keys' in extra
    assert f'session37 4 fault True {len(efi)} {profiles[w.MODE,True]} input {expected[9]}' in extra
    short=[x.split() for x in extra.splitlines() if x.startswith('VGA ')]
    assert [int(x[1]) for x in short]==list(range(1,26))
    assert short[19][-1]==short[20][-1] and short[20][2]=='f12'
    for name,i in [('activity',9),('restored',25)]:
        with Image.open(H/(name+'.png')) as im:
            assert im.size==(640,480) and t.sha(im.convert('RGB').tobytes())==short[i-1][-1]
    media=read('media')
    assert media.count(f'PASS dedicated desktop VGA {common[0][-1]} disk {expected[9]}')==2
    assert 'PASS desktop36 4 fault True' in read('r36')
    print('PASS 425 R37 frames, 56 main workflow disk comparisons, 11 PNG captures, 2 dedicated boots and R36 regression receipt')
if __name__=='__main__':replay()
