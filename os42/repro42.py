"""Reproduce public components and check saved VM evidence. No guest runs here."""
from lab42 import *
import re,json,statistics
def components():
    mod,ps=packages()
    masks=[]
    for port in (51001,53001):
        cfg=wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
        key=os.urandom(16)
        img,l=seed.image(mod,cfg,key)
        assert seed.image(mod,cfg,key)==(img,l)
        masks.append(net39.template(img,l,cfg,key))
    mask=masks[0]
    assert masks[1]==mask
    with seed.layer(),display.layer(),market.ecosystem(),net39.desktop(),ui38.install(w):
        shell=w.shell37.body(f.k.Bytes)
    sig,g,app,tx,ro,swap,n,hot,stamp,directory,end=struct.unpack_from('<8s10I',mask,l['db_plan']-3072)
    assert (sig,g,app,swap,end)==(b'PZLINK42',0,0,l['display_init'],abi.END)
    assert mask.count(shell)==1 and mask[hot-3072:hot-3024]==bytes.fromhex('31dbc3')+b'\xcc'*45
    assert mask[stamp-3072:stamp-3068]==b'0000'
    data={'selector.bin':boot42.selector(),'shell.bin':shell,
          'ata.bin':mask[l['disk42_probe']-3072:l['db_plan']-3072],
          'dbes.bin':mask[l['db_plan']-3072:l['db_end']-3072],
          'links.bin':mask[directory-3072:directory-3072+8*n]}
    assert len(data['links.bin'])==8*n
    meta=dict(efi_bytes=len(mask),template_sha256=t.sha(mask),slot_bytes=abi.BANK,workspace_bytes=abi.LIMIT-abi.B,
          text_bytes=tx,ro_bytes=ro,fixups=n,shortcut_rva=hot,stamp_rva=stamp,links_rva=directory,
          seed_rva={k:l[k] for k in sorted(l) if k.startswith('db_') or k in ('display_init','disk42_probe','report')},
          binaries={k:dict(bytes=len(x),sha256=t.sha(x)) for k,x in data.items()})
    data['components.json']=(json.dumps(meta,indent=2)+'\n').encode()
    for name,x in data.items():
        path=HERE/name
        assert key not in x
        if '--export' in sys.argv:
            with path.open('xb') as out:out.write(x)
        assert path.read_bytes()==x
        print('PASS',name,len(x),t.sha(x))
    print('PASS seed',len(mask),t.sha(mask),n,'references')
    return meta
def load(name):
    log=(HERE/(name+'.log')).read_text()
    assert 'Traceback' not in log and 'AssertionError' not in log
    return log
def replay(meta):
    pictures={};hashes={};preview=[];reset=[];unique=set()
    for n in (1,2,4,8):
        log=load('cpu%d'%n)
        assert 'PASS R42 %d vCPUs, one process, 0 -> 1 -> 2, A/B/A, both TPM indices, launcher and revocation'%n in log
        assert meta['template_sha256'] in log and meta['binaries']['selector.bin']['sha256'] in log
        assert re.findall(r'PZLIVE02 boot (\d)',log)==list('012')
        assert 'PASS F8 activated goals036' in log and 'PASS F8 activated tally1.pzapp' in log
        assert 'PASS revoked shortcut cannot launch' in log and log.count('PASS private RW/NX pages 392')==5
        if n==2:assert 'PASS discard' in log and 'PASS changed catalog' in log
        for j in range(3):
            assert 'DISK primary writes, operations, flushes, errors '+str((j*abi.BANK,j*3072,j,0)) in log
        frames=re.findall(r'^SCREEN (\w+) 2 \d ([0-9a-f]{64}) damage',log,re.M)
        assert [name for name,h in frames]==['gen0','preview1','gen1','goals','preview2','gen2','tally']
        for name,h in frames:
            with Image.open(HERE/(name+'.png')) as im:
                assert im.size==(1280,960) and t.sha(im.convert('RGB').tobytes())==h==pictures.setdefault(name,h)
        records=re.findall(r'DECODE gen (\d+) app (\w+) references (\d+) noncanonical displacements (\d+) slot (\w+) anchor (\w+)',log)
        builds=re.findall(r'PASS guest image (\d+) changed bytes (\d+) normalized (\w+)',log)
        times=list(map(float,re.findall(r'PREVIEW ms ([0-9.]+)',log)))
        elapsed=list(map(float,re.findall(r'RESET to live ms ([0-9.]+)',log)))
        assert len(records)==2*len(builds)==2*len(times)==(10 if n==2 else 4)
        assert len(elapsed)==2 and min(times+elapsed)>0
        chain={0:records[0][4:]};unique.add(chain[0])
        assert chain[0][1]==t.sha(bytes(32)+bytes.fromhex(chain[0][0]))
        for i,(gen,changed,masked) in enumerate(builds):
            parent,child=records[2*i:2*i+2]
            assert chain[int(gen)-1]==parent[4:]
            assert int(child[2])==meta['fixups'] and int(child[3])==13*(int(gen)%2)
            assert child[0]==gen and child[5]==t.sha(bytes.fromhex(parent[5]+child[4]))
            key=(gen,child[1])
            assert hashes.setdefault(key,(changed,masked))==(changed,masked)
            if child[1]!='0x5600':
                chain[int(gen)]=child[4:]
                preview.append(times[i])
        assert len(chain)==3
        reset.extend(elapsed)
        print('PASS',n,'vCPUs, final preview ms',times[-1],'F6 through live ms',*elapsed)
    assert len(unique)==4 and len(preview)==len(reset)==8
    assert set(pictures)=={p.stem for p in HERE.glob('*.png')}
    assert ('1','0x5601') in hashes and ('2','0x40200001') in hashes
    crash=load('crash')
    for label in ('db_before_extend','db_after_extend'):
        assert 'SIGKILL '+label+' RVA '+hex(meta['seed_rva'][label]) in crash
    assert crash.count('PASS rejected')==3 and 'PASS restored exact committed pair' in crash
    assert 'PASS signed Ring 3 calls 17 18 19 returned -13' in load('authority')
    binding=load('binding')
    assert binding.count('PASS rejected')==2 and 'PASS selector did not enroll' in binding
    errors=load('errors')
    assert 'PASS changed preview' in errors and '(8704, 17, 0, 1)' in errors and 'PASS generation 0 remains bootable' in errors
    assert all('PASS offline desktop '+k+' '+pictures[k] in load('media') for k in ('gen0','preview1','gen1'))
    assert 'PASS R41 4 vCPUs SVGA II' in load('r41') and 'PASS compositor restart' in load('r41')
    assert t.sha(bytes(1280*960*3)) in (HERE/'r41-first.log').read_text()
    print('Median installed preview and F6 through live ms',statistics.median(preview),round(statistics.median(reset),3))
    print('PASS 12 boots in four runs, normalized outputs, 28 pixel checks, TPM transitions, authority, I/O failures, recovery, offline and R41')
if __name__=='__main__':
    meta=components()
    if '--export' not in sys.argv:replay(meta)
