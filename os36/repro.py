"""Deterministic byte replay, disk prediction and cross-VM evidence checks."""
from components import *
from PIL import Image
import re
H=z.HERE
def read(name):
    text=(H/(name+'.log')).read_text()
    assert 'Traceback' not in text and 'timeout' not in text
    return text
def main():
    mod,ps=packages()
    for name,data in export().items():assert (H/name).read_bytes()==data
    profiles={}
    for mode,fault in [('catalog36',False),('desktop36',False),('desktop36',True)]:
        efi,labels=z.image(mod,mode,fault)
        assert z.image(mod,mode,fault)==(efi,labels)
        profiles[mode,fault]=t.sha(efi)
        print(mode,'fault',fault,len(efi),t.sha(efi))
    disk,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    work=medium('desktop36',ps,disk)
    print('catalog and work media',t.sha(disk),t.sha(work))
    common=None;images={};total=0
    for n in (1,2,4,8):
        fault=n in (2,4)
        log=read('cpu'+str(n))
        assert 'boot catalog36 %d '%n+profiles['catalog36',False] in log
        assert f'PASS catalog36 {n} 4 {t.sha(disk)} ' in log
        assert f'desktop36 {n} fault {fault} {len(efi)} '+profiles['desktop36',fault] in log
        assert f'PASS desktop36 {n} fault {fault} unchanged disk and TPM {t.sha(work)}' in log
        assert log.count('44 guard gaps, NX, no writable executable aliases')==2
        rows=[line.split() for line in log.splitlines() if line.startswith('VGA ')]
        assert [int(r[1]) for r in rows]==list(range(1,len(rows)+1))
        assert f'PASS {len(rows)} full VGA and back-buffer comparisons, keys {{2: 54, 3: 7}}' in log
        total+=len(rows)
        stable=[(r[2],r[4],r[-1]) for r in rows if not r[2].startswith('motion')]
        if common is None:common=stable
        assert common==stable and len(stable)==63
        for r in rows:
            if r[2] in images:assert images[r[2]]==r[-1] or not r[2].startswith('motion')
            images[r[2]]=r[-1]
        for i in (2,3):
            steps=[int(r[2].split('_')[1]) for r in rows if r[2].startswith('motion%d_'%i)]
            assert len(steps)>=3 and steps==sorted(set(steps)) and steps[-1]==32
            assert f'PASS animation {i} 0 90 {steps}' in log
        print(n,'vCPU',len(rows),'frames',len(stable),'common non-animation frames')
    for name in ('initial','recovery','selection','scroll'):
        with Image.open(H/(name+'.png')) as im:
            assert im.size==(640,480) and t.sha(im.convert('RGB').tobytes())==images[name]
    assert 'PASS 19 exact frames' in read('legacy') and 'PASS desktop35' in read('legacy')
    assert len(re.findall(r'^PASS [a-z]+ 4 ',read('regression'),re.M))==9
    assert 'PASS enrolled Q35/SMM' in read('secure')
    assert 'native renders 216' in read('host') and 'PASS grapheme' in read('host')
    print('PASS',total,'SDK frames, 4 VGA PNGs, signed clients, 3 repeated EFI profiles and regression receipts')
if __name__=='__main__':main()
