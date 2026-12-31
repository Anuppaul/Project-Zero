"""Reconstruct public bytes and check saved receipts. No fresh VM runs here."""
from check40 import *
import publisher40 as pack,json,re,statistics

def components():
    mod,ps=packages()
    templates=[]
    for port in (53001,54001):
        cfg=wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
        key=os.urandom(16)
        image,labels=market.image(mod,cfg,key)
        assert market.image(mod,cfg,key)==(image,labels)
        templates.append(net39.template(image,labels,cfg,key))
    assert templates[0]==templates[1]
    mask=templates[0]
    with market.ecosystem(),net39.desktop(),ui38.install(w):
        shell=w.shell37.body(f.k.Bytes)
    assert mask.count(shell)==1
    start=labels['cat_read']
    service=mask[start-0xc00:labels['market_end']-0xc00]
    assert service.endswith(bytes.fromhex('31c0c3'))
    assert mask.count(service)==1 and service.count(mod)==1
    for name in dist.FILES:
        blob=ps[name]
        if name.endswith('pzapp'):
            ident,rights,n,ver,pub,entry,ro,rw=struct.unpack_from('<8I',blob,12)
            title=blob[65800:65812].rstrip().decode()
            assert title.encode() not in mask and blob[256:256+n] not in mask
            body=pack.application(pub,ident&0xfffff,title,ver,rights,entry,blob[256:256+n],
                                  blob[65812:65792+ro],blob[69888:69888+rw])
            lo=pub*256
            signing=ps['keys0002'][lo:lo+256]
        else:
            body=pack.policy(3,2,[blob[k:k+256] for k in (256,512,768)])
            signing=mod
        assert pack.seal(body,blob[-256:][::-1],signing)==blob
    disk,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    work=desktop_media(disk)
    data={'registry.bin':service,'shell.bin':shell}
    meta=dict(efi_bytes=len(image),template_sha256=t.sha(mask),catalog_sha256=t.sha(disk),
        desktop_sha256=t.sha(work),media_sha256=t.sha(dist.media([ps[k] for k in dist.FILES])),
        registry_rva=start,registry_offsets={k:labels[k]-start for k in
        ('policy_verify','pkg_verify','reg_mount','cat_commit','before_extend','after_extend',
         'reg_step','app_apply40','policy_apply40','reg_admit','market_command','parcel_read',
         'market_step','seal_preview','activate40','installed40','retire40','market_end')},
        binaries={k:{'bytes':len(x),'sha256':t.sha(x)} for k,x in
                  list(data.items())+[(name,ps[name]) for name in dist.FILES]})
    data['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for name,x in data.items():
        path=HERE/name
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(x)
        assert path.read_bytes()==x
        print('PASS',name,len(x),t.sha(x))
    print('PASS normalized EFI',len(mask),t.sha(mask),'and 6 detached signatures')
    return meta,ps,work

def replay(info,ps,work):
    def read(name):
        text=(HERE/name).read_text()
        assert 'Traceback' not in text and 'AssertionError' not in text
        return text
    first=Oracle(work)
    for name in (T1,H,T2):first.commit(ps[name])
    first.commit(('revoke',3))
    damaged=Oracle(first.raw)
    damaged.raw[damaged.offset(4)+256]^=1
    offline=Oracle(first.raw);offline.commit(('remove',3))
    policy=Oracle(offline.raw)
    for action in [ps[T3],ps[KEYS],('remove',3),('remove',4)]:policy.commit(action)
    for cpu in (1,2,4,8):
        log=read('cpu%d.log'%cpu)
        assert f'PASS R40 lifecycle {cpu} vCPUs' in log and info['catalog_sha256'] in log
        assert log.count(info['template_sha256'])==6 and log.count('PASS supervisor leaves')==7
        for name,x in [('invalid',Oracle(work)),('first',first),('damaged',damaged),('offline',offline),
                       ('policy',policy),('clean',Oracle(policy.raw))]:
            assert f'PASS cold receipt {name} disk {t.sha(x.raw)} TPM {x.digest().hex()} writes {x.writes} flushes {x.flush}' in log
        for term in ['PASS changed signature','PASS changed installed code','PASS persistent floor',
                     'PASS cold tombstones','PASS concurrent independent','PASS persisted local revocation',
                     'PASS restore-key rc -13']:
            assert term in log
        assert log.count('VGA ')==6
        for name,digest in re.findall(r'VGA (\w+) ([0-9a-f]{64})',log):
            with Image.open(HERE/(name+'.png')) as im:assert t.sha(im.convert('RGB').tobytes())==digest
        times=[float(x) for x in re.findall(r' rc 0 generation \d+ Enter to redraw ms ([\d.]+)',log)]
        assert len(times)==9
        print('PASS CPU',cpu,'nine accepted commits, ms min/median/max',min(times),statistics.median(times),max(times))
    cut=Oracle(work);cut.commit(ps[T1])
    for phase,x in [('before_extend',Oracle(work)),('after_extend',cut)]:
        assert f'PASS SIGKILL {phase} selected generation {x.gen} disk {t.sha(cut.raw)} TPM {x.digest().hex()}' in read('crash.log')
    assert 'signed substitution rejected, reverified v8 launched on unchanged EFI' in read('independent.log')
    assert 'PASS dedicated desktop VGA' in read('media.log') and info['media_sha256'] in read('media.log')
    assert 'PASS R39 desktop 4 vCPUs' in read('r39.log') and 'PASS independent PCAP' in read('r39.log')
    print('PASS recorded disks, TPM anchors, VGA hashes, interruption tests, enrollment, media and R39 regression')
if __name__=='__main__':
    args=components()
    if '--export' not in sys.argv:replay(*args)
