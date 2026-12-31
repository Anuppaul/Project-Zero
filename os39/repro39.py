"""Reproduce the public artifacts. No keys or complete lab ESP are exported."""
from route39 import *
import json,re
def components():
    mod,ps=packages()
    templates=[]
    for cfg in (CONFIG,wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',54001,54002)):
        key=os.urandom(16)
        img,l=net39.image(mod,cfg,key)
        assert net39.image(mod,cfg,key)==(img,l)
        templates.append(net39.template(img,l,cfg,key))
    assert templates[0]==templates[1]
    mask=templates[0]
    start=l['link_identity']
    network=mask[start-0xc00:l['display_init']-0xc00]
    with net39.desktop(),ui38.install(w):
        shell=w.shell37.body(f.k.Bytes)
    assert img.count(shell)==1 and l['svc_init']==l['svc_step'] and 'svc_frame' not in l
    assert [ps[name][16] for name in NAMES]==[13,29,5]
    disk,*_=m.expected(medium('catalog36',ps),ps,m.TX['catalog36'],mod)
    work=desktop_media(disk)
    data={'network.bin':network,'shell.bin':shell}
    meta=dict(efi_bytes=len(img),template_sha256=t.sha(mask),catalog_sha256=t.sha(disk),desktop_sha256=t.sha(work),
              supervisor_offset=NET,supervisor_bytes=net39.LIMIT-NET,
              network_rva=start,zero_ranges=[[l['ip_configuration']-start,24],[l['dtls_psk']+20-start,16]],
              offsets={n:l[n]-start for n in ('link_identity','link_api','link_grant','link_poll','ip_work','ip_route',
                 'dns_answer','tls_begin','tls_keys','tls_confirm','tls_send','tls_prf','tls_ccm','ccm_aes')},
              binaries={n:{'bytes':len(x),'sha256':t.sha(x)} for n,x in data.items()})
    data['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for n,x in data.items():
        path=HERE/n
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(x)
        assert path.read_bytes()==x
        print('PASS',n,len(x),t.sha(x))
    print('PASS deterministic masked EFI',len(mask),t.sha(mask),'two profiles, independent ephemeral credentials')
    return meta
def replay(info):
    def read(n):
        log=(HERE/n).read_text()
        assert 'Traceback' not in log and 'AssertionError' not in log
        return log
    expected=info['desktop_sha256']
    for cpu in (1,2,4,8):
        log=read('cpu%d.log'%cpu)
        assert f'PASS R39 desktop {cpu} vCPUs' in log and expected in log and info['catalog_sha256'] in log
        for name,digest in re.findall(r'VGA (\w+) ([0-9a-f]{64})',log):
            with Image.open(HERE/(name+'.png')) as im:assert t.sha(im.convert('RGB').tobytes())==digest
        assert log.count('VGA ')==3 and 'PASS four active user address spaces' in log
        assert 'PASS wrong server key' in log and 'PASS real QMP link down/up' in log
        assert 'PASS independent PCAP' in log and 'PASS reclaimed slot' in log
        assert 'PASS authenticated sessions, sent, delivered, dropped, retries, resets 6 16 13' in log
        if cpu in (2,8):assert info['template_sha256'] in log
    alt=read('routes.log')
    assert expected in alt and 'PASS alternate network and offline' in alt and 'PASS split handshake flights' in alt
    assert 'PASS dedicated desktop VGA' in read('media.log') and 'PASS hardware38 4' in read('r38.log')
    print('PASS recorded desktop, network, media and regression receipts plus decoded VGA pixel hashes')
if __name__=='__main__':
    info=components()
    if '--export' not in sys.argv:replay(info)
