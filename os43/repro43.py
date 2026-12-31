"""Rebuild public slices and independently correlate the saved VM receipts."""
from lab43 import *
import gzip,json,re
import probe43

def components():
    mod,ps=packages()
    pair=b'PZ43-PUBLIC-PAIR'
    media={'QUALIFY.EFI':probe43.image()[0]}
    meta={'public_pair_hex':pair.hex()}
    for locked,name in [(False,'developer'),(True,'sealed')]:
        samples=[]
        for port in (52000,53000):
            cfg=wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
            key=os.urandom(16)
            img,l=native.image(mod,cfg,key,pair,locked)
            assert native.image(mod,cfg,key,pair,locked)==(img,l)
            samples.append(net39.template(img,l,cfg,key))
        mask=samples[0]
        assert mask==samples[1]
        off=l['db_request']-3072
        if locked:
            assert mask[off]==233 and struct.unpack_from('<i',mask,off+1)[0]+l['db_request']+5==l['ui_denied']
        else:
            assert mask[off:off+7]==bytes.fromhex('83bd8000000001')
            flush=l['boot43_flush']-3072
            assert mask[flush:flush+7]==bytes.fromhex('66baf701 b0e7 ee')
            media['banks.bin']=mask[l['disk42_probe']-3072:l['db_plan']-3072]
            media['dbes.bin']=mask[l['db_plan']-3072:l['db_end']-3072]
        for i,role in enumerate(('disk42_probe','copy43_probe')):
            start=l[role]-3072
            assert mask.count(native.claim(pair,bool(i)))==1
            assert bytes.fromhex('66baf601 b0%02x ee'%(0xa0+i*16)) in mask[start:start+96]
        # A public placeholder digest describes the sealed byte template
        # only. No lab key, application image or signed ESP is exported.
        loader,labels=recovery43.selector(pair,digest(b'R43 reference only') if locked else None)
        media[name+'.bin']=loader
        meta[name]=dict(unsigned_efi_bytes=len(mask),normalized_sha256=t.sha(mask),
            resident_rvas={k:l[k] for k in ('disk42_probe','copy43_probe','mirror_begin','mirror_write','mirror_compare',
                'mirror_durable','primary_write','db_before_extend','db_after_extend','db_request','ui_denied')},
            selector_rvas={k:labels[k] for k in ('check_rescue','try_bank','read_nv','record','repair_write','repair_flush','repair_read')})
        if not locked:
            meta[name]['resident_rvas'].update(boot43_sync=l['boot43_sync'],boot43_flush=l['boot43_flush'])
    meta['files']={k:dict(bytes=len(x),sha256=t.sha(x)) for k,x in media.items()}
    media['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for file,data in media.items():
        p=HERE/file
        if '--export' in sys.argv and file!='QUALIFY.EFI':
            with p.open('xb') as out:out.write(data)
        assert p.read_bytes()==data
        print('PASS',file,len(data),t.sha(data))
    return meta

def read(name):
    data=(HERE/(name+'.log')).read_text()
    assert 'Traceback' not in data and 'AssertionError' not in data
    return data

def replay(meta):
    probe=read('inventory')
    for key in ('pc','q35'):
        assert 'PASS '+key+' UEFI inventory and 32 scratch sweeps' in probe
        with Image.open(HERE/(key+'.png')) as im:
            assert 'SCREEN %s %d %d %s'%(key,*im.size,t.sha(im.convert('RGB').tobytes())) in probe
    for n in (2,4):
        log=read('cpu%d'%n)
        assert f'PASS R43 {n} vCPUs' in log and 'PASS missing mirror' in log
        assert re.findall('PZLIVE02 boot (\\d+)',log)==['0','1','2','0','0']
        rows=re.findall(r'DECODE gen (\d+) app (\w+) references (\d+) noncanonical displacements (\d+) slot (\w+) anchor (\w+)',log)
        assert [r[0] for r in rows]==list('011223')
        assert rows[1]==rows[2] and rows[3]==rows[4]
        prev='00'*32
        for i,app,index in [(0,'0x0',0),(1,'0x5601',1),(2,'0x5600',3),(3,'0x5600',5)]:
            gen,ident,count,changed,slot,anchor=rows[index]
            assert ident==app and int(count)==6118 and int(changed)==19*(i%2)
            assert t.sha(bytes.fromhex(prev+slot))==anchor
            if i in (1,2):assert 'both copies '+slot in log
            prev=anchor
        assert 'UEFI writes (1572864, 12, 1, 0)' in log
        print('PASS',n,'vCPUs, resident boots and hash chain')
    power=read('power')
    for label in ('mirror_compare','primary_write','db_before_extend','db_after_extend'):
        assert 'PASS SIGKILL '+label+' RVA '+hex(meta['developer']['resident_rvas'][label]) in power
    assert 'PASS post-commit loss' in power
    assert 'PASS OVMF Secure Boot' in read('secure') and 'PASS signed selector refused' in read('secure')
    assert 'different signed pin denies' in read('pin') and 'PASS read-only signed' in read('spare')
    assert 'PASS offline release' in read('media')
    original=read('cache-before')
    assert original.count('PC stable after cut False')==2
    cache=read('volatile')
    for label in ('PC','Q35'):
        assert 'PASS '+label+' cut inside repair, lost volatile bytes' in cache
        assert label+' resident entry 0 (1572864, 1, 0)' in cache
        assert label+' resident entry 1 (0, 0, 0)' in cache
        assert 'PASS '+label+' repair survived cache loss, second boot had no OS writes' in cache
    replay_log=read('replay')
    for message in ('no TPM, no writes','replay of both complete seed disks rejected','current archive alone restored'):
        assert 'PASS '+message in replay_log
    assert 'AssertionError' in (HERE/'barrier-first.log').read_text()
    for name in ('barrier','barrier-repeat','barrier-last'):
        run=read(name)
        assert 'PASS failed ATA flush' in run and 'PASS fresh boot retried' in run
    faults=read('fault')
    assert faults.count('PASS refused')==3 and 'PASS interrupted UEFI repair' in faults and 'sector 18 archive EIO' in faults
    for name,seconds in [('baseline',600),('resident',600),('final',300)]:
        with gzip.open(HERE/(name+'.log.gz'),'rt') as f:log=f.read()
        r=re.search(r'PASS elapsed ([\d.]+) cycles (\d+) edits (\d+) frames (\d+) restart checks (\d+)',log)
        elapsed=float(r[1])
        cycles,edits,frames,checks=map(int,r.groups()[1:])
        assert elapsed>=seconds and edits==cycles*2 and frames>=edits and checks==(cycles+9)//10
        assert log.count('PASS live slot')==1+edits+checks
        assert log.count('PASS private RW/NX')==1+checks
        assert log.count('PZLIVE02 boot')==1 and 'no reboot, disk and TPM verified' in log
        print('PASS',name,*r.groups())
    print('PASS probe, recovery, publication boundaries and independent evidence checks. Physical acceptance remains open.')
if __name__=='__main__':
    meta=components()
    if '--export' not in sys.argv:replay(meta)
