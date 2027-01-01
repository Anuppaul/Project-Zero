"""Re-link the service region without keys. Verify PE flags and critical edges."""
import native43i as b
from components43h import sections,text,dest
import json,sys,hashlib,struct
from pathlib import Path
HERE=Path(__file__).resolve().parent

def digest(data):return hashlib.sha256(data).hexdigest()

def inspect(img,s):
    sec=sections(img)
    assert sec['.data'][:2]==(0x400000,s['release_state'])
    start,end=s['i_service'],s['i_end']
    assert 4096<start<end==4096+sec['.text'][0]
    assert dest(img,s['chosen']+5,'e8')==start
    code=text(img,start,end-start)
    assert code.count(bytes.fromhex('42ff1419'))==1
    assert text(img,s['i_read'],6)==bytes.fromhex('41bb18000000')
    assert text(img,s['i_send'],6)==bytes.fromhex('41bb20000000')
    assert text(img,s['i_bad'],10)==bytes.fromhex('b8010000004883c438c3')
    edges=[]
    for name,target in [('i_write','i_send'),('i_write','rel_flush'),('i_write','i_barrier'),
                        ('i_write','i_read'),('i_service','i_devices'),('i_service','i_layout'),
                        ('i_service','i_command'),('i_layout','h_plan'),('i_import','fs_begin'),
                        ('i_import','fs_commit'),('i_fetch','n_sha256'),('i_home','fs_scan_slot')]:
        lo=s[name]
        hi=s[{'i_write':'i_barrier','i_service':'i_bad','i_layout':'i_command',
              'i_import':'i_snapshot','i_fetch':'i_scrub','i_home':'i_import'}[name]]
        hits=[at for at in range(lo,hi) if text(img,at,1)==b'\xe8' and dest(img,at,'e8')==s[target]]
        assert len(hits)==(2 if name in ('i_fetch','i_home') else 1),(name,target,hits)
        edges.extend(hits)
    assert edges[:4]==sorted(edges[:4])
    assert s['i_publish']<s['i_before_extend']<s['i_after_extend']<s['i_slot']
    return code,edges

def build(n,seed=3):
    work=bytearray(8<<20)
    work[8192:8200]=b'PZFSC001'
    pair=bytes([seed])*16
    img,s=b.selector(pair,2*pair,b'fixture',2*pair,0x5254000000000000+seed,n,work)
    code,edges=inspect(img,s)
    positions=[s['chosen']+6,s['i_send']+2,s['i_read']+2,*[p+1 for p in edges]]
    for addr in positions:
        mutant=bytearray(img)
        mutant[addr-3072]^=1
        try:inspect(mutant,s)
        except AssertionError:continue
        raise AssertionError(('accepted changed edge',addr))
    meta=dict(first=s['i_service'],bytes=len(code),sha256=digest(code),unsigned_efi=len(img),
              sectors=n,checked_calls=edges,mutations=len(positions),
              symbols={k:v for k,v in s.items() if k.startswith(('i_','fs_','h_','blk_'))})
    return code,(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()

def main(export=False):
    result=build(196613)
    assert build(196613,12)==result
    for name,data in zip(['storage.bin','components.json'],result):
        if export:(HERE/name).write_bytes(data)
        assert (HERE/name).read_bytes()==data
        print('PASS',name,len(data),digest(data))
    for n in [131072,135169,147457,163847,196613,262144,4294967295]:
        raw,meta=build(n)
        print('REGION',n,len(raw),digest(raw),json.loads(meta)['mutations'])
    for n in [131071,4294967296]:
        try:b.capacity(n)
        except ValueError:continue
        raise AssertionError(n)

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--export']):raise SystemExit('use Python with assertions')
    main(bool(sys.argv[1:]))
