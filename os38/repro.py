"""Rebuild both EFI variants and replay all externally observed receipts."""
from check38 import *
import re,json

def components():
    mod,ps=packages()
    profiles={}
    for fault in [False,True]:
        img,l=driver.image(mod,fault=fault)
        assert driver.image(mod,fault=fault)==(img,l)
        profiles[fault]=t.sha(img)
        print('session38',len(img),'exception',fault,t.sha(img))
    img,l=driver.image(mod)
    with ui38.install(w):
        shell=w.shell37.body(f.k.Bytes)
        compositor=w.overlay37.worker(f.k.Bytes)
    # A PE RVA in .text maps to file offset RVA - 0xC00 in this container.
    start=l['board_poll']
    end=l['usage38']+2*83
    drivers=img[start-0xc00:end-0xc00]
    assert drivers[:3]==bytes.fromhex('9cfafc')
    assert img.count(drivers)==img.count(shell)==img.count(compositor)==1
    payloads={'drivers.bin':drivers,'shell.bin':shell,'compositor.bin':compositor}
    meta={'image_sha256':t.sha(img),'driver_text_rva':start,
          'entries':{n:l[n]-start for n in ('board_poll','peripheral_action','nv_init','nv_export','nv_import',
          'pcm_init','pcm_play','pcm_record','usb_init','usb_poll','keyboard38','mouse38')},
          'binaries':{k:{'bytes':len(v),'sha256':t.sha(v)} for k,v in payloads.items()}}
    payloads['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for name,data in payloads.items():
        path=HERE/name
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(data)
        assert path.read_bytes()==data
        print(name,len(data),t.sha(data))
    disk,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    return profiles,t.sha(disk),t.sha(desktop_media(disk))

def read(name):
    s=(HERE/(name+'.log')).read_text()
    assert 'Traceback' not in s and 'timeout' not in s
    return s
def run():
    profiles,catalog,work=components()
    original=fixture38()
    updated=original[:4096]+sector('focus38')+original[4608:]
    pcm=bytearray()
    for i in range(4096):
        value=(4096-i)*4
        if (4096-i)//32%2:value=-value
        pcm.extend(struct.pack('<hh',value,-value))
    frames=None
    total=0
    for n in (1,2,4,8):
        s=read('cpu'+str(n))
        assert f'PASS catalog36 {n} 4 {catalog}' in s
        assert f'PASS hardware38 {n} PZFS + catalog and TPM unchanged {work}' in s
        assert 'PASS SQ/CQ wrap, command completions 22 phase 0' in s
        assert f'PASS stereo output 16384 {t.sha(pcm)}' in s and t.sha(updated) in s
        assert 'PASS cold read after restart 5 frames' in s
        assert s.count('PASS supervisor-only DMA and MMIO')==3 and s.count('PASS reattached')==2
        assert re.findall(r'^R38 uans fault .* EFI 1300992 ([0-9a-f]+)$',s,re.M)==[profiles[n==4],profiles[False]]
        rows=[(r.split()[2],r.split()[-1]) for r in s.splitlines() if r.startswith('VGA ')]
        if frames is None:frames=rows
        assert len(rows)==42 and frames==rows
        total+=len(rows)
        print('PASS',n,'vCPUs',len(rows),'matched frames, exact NVMe and PCM payloads')
    for name,i in dict(launcher=1,pointer=2,focus=9,action=11,save=21,loaded=30,recovery=37,cold=42).items():
        with Image.open(HERE/(name+'.png')) as im:
            assert im.size==(640,480) and t.sha(im.convert('RGB').tobytes())==frames[i-1][1],name
    for case in ['duplex','missing','corrupt','unmarked','readonly']:
        s=read(case)
        assert profiles[False] in s and f'PASS catalog36 2 4 {catalog}' in s
        count=len(re.findall('^VGA ',s,re.M))
        assert f'PASS {case} {count} frames, unchanged TPM, PZFS and NVMe fixture' in s
        if case=='duplex':assert 'PASS ALSA file sink exact stereo capture '+t.sha(input_signal()) in s
        if case=='readonly':assert 'write completion status' in s
        total+=count
        print('PASS',case,count,'frames')
    assert f'PASS dedicated desktop VGA {frames[0][1]} disk {work}' in read('media')
    assert 'PASS session37 4 fault True unchanged catalog and TPM, total frames 100' in read('r37')
    print('PASS',total,'R38 full comparisons, eight PNGs, media boot and R37 regression receipt')
if __name__=='__main__':
    if '--export' in sys.argv:components()
    else:run()
