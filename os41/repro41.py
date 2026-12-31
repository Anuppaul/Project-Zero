"""Rebuild direct binary slices and verify recorded VM results, without booting."""
from lab41 import *
from check40 import Oracle,T1
import re,json,statistics

def components():
    mod,ps=packages()
    templates=[]
    for port in (53001,54001):
        cfg=wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
        key=os.urandom(16)
        image,labels=display.image(mod,cfg,key)
        assert display.image(mod,cfg,key)==(image,labels)
        templates.append(net39.template(image,labels,cfg,key))
    mask=templates[0]
    assert templates[1]==mask
    with display.layer(),market.ecosystem(),net39.desktop(),ui38.install(w):
        shell=w.shell37.body(f.k.Bytes)
    start=labels['display_init']
    code=mask[start-0xc00:labels['gpu_end']-0xc00]
    assert mask.count(code)==mask.count(shell)==1
    assert code.startswith(bytes.fromhex('9c fa fc 53 55')) and 'ui_span' not in labels
    assert code.endswith(b'\x31\xc0\xe9'+struct.pack('<i',labels['gpu_return']-labels['gpu_end']))
    assert struct.pack('<Q',gpu.FIFO) in code
    disk,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    work=desktop_media(disk)
    expected=Oracle(work);expected.commit(ps[T1])
    data={'gpu.bin':code,'shell.bin':shell}
    meta=dict(efi_bytes=len(image),template_sha256=t.sha(mask),catalog_sha256=t.sha(disk),
        desktop_sha256=t.sha(work),installed_sha256=t.sha(expected.raw),installed_tpm=expected.digest().hex(),
        workspace_offset=G,workspace_bytes=gpu.LIMIT-G,display_rva=start,
        offsets={k:labels[k]-start for k in ('gpu_scan','gpu_map_fb','gpu_config','gpu_dispi',
            'gpu_action','gpu_reset','gpu_submit','gpu_fence','gpu_probe','display_present',
            'gpu_dirty','gpu_fault','gpu_area','gpu_row','gpu_solid','gpu_pixels','gpu_blit',
            'gpu_soft2','gpu_done','gpu_end')},
        binaries={k:{'bytes':len(x),'sha256':t.sha(x)} for k,x in data.items()})
    data['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for name,x in data.items():
        path=HERE/name
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(x)
        assert path.read_bytes()==x
        print('PASS',name,len(x),t.sha(x))
    print('PASS normalized EFI',len(mask),t.sha(mask))
    return meta

def read(name):
    log=(HERE/name).read_text()
    assert 'Traceback' not in log and 'AssertionError' not in log
    return log
def replay(meta):
    seen={};samples={};total=0
    for n in (1,2,4,8,0):
        log=read('cpu%d.log'%n if n else 'vga.log')
        label='SVGA II' if n else 'standard VGA'
        assert f'PASS R41 {n or 2} vCPUs {label} disk '+meta['installed_sha256']+' TPM '+meta['installed_tpm'] in log
        for tag in ('catalog_sha256','desktop_sha256','template_sha256'):
            assert meta[tag] in log
        assert meta['binaries']['shell.bin']['sha256'] in log
        assert 'PASS four active user trees' in log and log.count('PASS supervisor leaves')==2
        counters=re.search(r'^COUNTS .*?pending (.+)$',log,re.M)[1]
        checked,accelerated,partial,hw,soft,fills,copies,wraps,probes,miss=map(int,counters.split())
        assert soft and partial
        total+=checked
        if n:
            assert checked==46 and min(accelerated,hw,fills,copies,wraps,probes)>0
            assert 'PASS CONFIG_DONE loss' in log and 'PASS compositor restart' in log
            sync=int(re.search(r'trace writes SYNC (\d+)',log)[1])
            assert sync==hw+probes+miss
        else:assert checked==13 and not (accelerated or hw or fills or copies or wraps or probes or miss)
        frames=re.findall(r'^SCREEN (\w+) (\d) (\d) ([0-9a-f]{64}) damage',log,re.M)
        assert len(frames)==(10 if n else 3)
        for name,k,mode,digest in frames:
            with Image.open(HERE/(name+'.png')) as im:
                assert im.size==(640*int(k),480*int(k))
                assert t.sha(im.convert('RGB').tobytes())==digest and seen.setdefault(name,digest)==digest
        rows=re.findall(r'^TIMING (\d) (\d) key_ms (.+) present_tsc (.+) frame_tsc (.+)$',log,re.M)
        assert len(rows)==(4 if n else 1)
        for scale,backend,*metrics in rows:
            cols=[list(map(float,metric.split())) for metric in metrics]
            assert all(len(col)==8 and min(col)>0 for col in cols)
            assert all(x<=y for x,y in zip(*cols[1:]))
            if n:
                group=samples.setdefault((scale,backend),[[],[],[]])
                for col,values in zip(group,cols):col.extend(values)
        print('PASS',label,n or 2,'vCPUs',checked,'frames')
    assert seen['desktop']==seen['legacy']
    assert set(seen)=={p.stem for p in HERE.glob('*.png')}
    assert 'PASS separately signed Ring 3 calls 14 15 16 returned -13' in read('authority.log')
    recovery=read('recovery.log')
    assert meta['template_sha256'] in recovery and 'PASS eight deferred-pitch probes' in recovery
    for i in range(1,9):
        assert f'PASS cycle {i} lost register {1 if i%2 else 20} scale {2-i%2} epoch {3+i*3} pixels' in recovery
    assert 'PASS repeated recovery 35 checkpoints 9 resets 9 automatic fallbacks' in recovery
    assert 'PASS SVGA device trace' in recovery
    print('PASS eight lost-register cycles plus pitch deferral, 35 additional checkpoints')
    media=read('media.log')
    assert media.count('PASS dedicated desktop')==2 and all(seen[x] in media for x in ('launcher','standard'))
    assert 'PASS R40 lifecycle 4 vCPUs' in read('r40.log')
    for k,cols in sorted(samples.items()):
        assert all(len(col)==32 for col in cols)
        print('Median scale/backend',*k,'ms, present TSC, frame TSC',*[round(statistics.median(col),3) for col in cols])
    print('PASS',total,'checkpoints, device counters, screenshots, catalog, TPM, authority, media and regression receipts')
if __name__=='__main__':
    meta=components()
    if '--export' not in sys.argv:replay(meta)
