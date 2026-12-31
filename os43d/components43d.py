"""Rebuild and inspect the public release-device page without shipping lab keys."""
from lab43d import lab,native as code
import json,os,struct,sys
from unittest.mock import patch
import lab39

def components(export=False):
    mod,_=lab.packages()
    public=json.loads((code.HERE.parent/'os43/components.json').read_text())
    pair=bytes.fromhex(public['public_pair_hex'])
    masks=[]
    signed=[]
    for port in (52000,53000):
        cfg=lab.wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
        key=os.urandom(16)
        old,labels=code.base.legacy(mod,cfg,key,pair)
        assert lab.t.sha(lab.net39.template(old,labels,cfg,key))==public['developer']['normalized_sha256']
        sealed,symbols=code.base.legacy(mod,cfg,key,pair,True)
        assert lab.t.sha(lab.net39.template(sealed,symbols,cfg,key))==public['sealed']['normalized_sha256']
        sealed,symbols=code.image(mod,cfg,key,pair,True)
        signed.append(lab.net39.template(sealed,symbols,cfg,key))
        img,l=code.image(mod,cfg,key,pair)
        assert code.image(mod,cfg,key,pair)==(img,l)
        masks.append(lab.net39.template(img,l,cfg,key))
    assert masks[0]==masks[1] and signed[0]==signed[1]
    start=l['disk42_probe']-3072
    page=img[start:start+4096]
    assert l['db_plan']-start-3072==4096
    assert img[l['boot43_flush']-3072:l['boot43_flush']-3065]==bytes.fromhex('66baf701 b0e7 ee')
    assert bytes.fromhex('b900001000 66baf603') not in page
    for role,name in enumerate(('disk42_','copy43_')):
        off=l[name+'probe']-3072
        admit=l[name+'admit']-3072
        recheck=l[name+'recheck']-3072
        assert img[off:off+8]==bytes.fromhex('4183bf')+struct.pack('<I',code.DIAG+32)+b'\x03'
        assert img[recheck:recheck+9]==bytes.fromhex('66baf603 ec 24e9 3c40')
        assert img[recheck+15:recheck+22]==bytes.fromhex('41ff87')+struct.pack('<I',code.RETRIES)
        for site,opcode,target in [(off+8,'0f82',admit),(recheck+9,'0f84',admit),
                                    (recheck+22,'e9',l[name+'bad']-3072)]:
            end=site+len(bytes.fromhex(opcode))
            assert img[site:end]==bytes.fromhex(opcode)
            assert end+4+struct.unpack_from('<i',img,end)[0]==target
        off=admit
        assert img[off+10:off+14]==b'ATAC'
        assert struct.unpack_from('<I',img,off+18)[0]==role
        assert bytes.fromhex('66baf601 b0%02x ee'%(160+16*role)) in img[off:off+256]
        assert page.count(code.base.prior.claim(pair,bool(role)))==1
        seq=img[l[name+'wait']-3072:l[name+'bad']-3072]
        assert seq.count(bytes.fromhex('66ba08b0 ed 25ffffff00'))==2
        assert seq.count(bytes.fromhex('41817b18')+struct.pack('<I',code.base.BUDGET))==1
    work=img[l['blk_init']-3072:l['fs_hash']-3072]
    assert work.count(bytes.fromhex('66ba08b0 ed 25ffffff00'))==2
    assert work.count(bytes.fromhex('4181fa')+struct.pack('<I',code.base.BUDGET))==1
    assert bytes.fromhex('b900001000 66ba7603') not in work
    assert bytes.fromhex('25feffffff 3d00b00000') in work
    with (lab.profile(),patch.object(code.work.block,'emit',code.work.emit),
          patch.object(lab39.z,'Validate',lab39.net39.Validate)):
        seed,sl=lab.t.image(mod,'catalog36')
    assert seed[sl['blk_init']-3072:sl['fs_hash']-3072]==work
    sealed_work=sealed[symbols['blk_init']-3072:symbols['fs_hash']-3072]
    alternate=work
    for before,after in [('b8000b0080','b800f80080'),('3d86801371','3d86801829'),
                         ('b8800b0080','b844f80080'),('eda8010f84','eda8800f84'),
                         ('b8400b0080','b840f80080'),('25feffffff3d00b00000','2580ffffff3d00060000'),
                         ('66ba08b0ed','66ba0806ed')]:
        assert bytes.fromhex(before) in alternate
        alternate=alternate.replace(bytes.fromhex(before),bytes.fromhex(after))
    assert alternate==sealed_work
    entry=symbols['db_request']
    assert sealed[entry-3072]==0xe9 and entry+5+struct.unpack_from('<i',sealed,entry-3071)[0]==symbols['ui_denied']
    plan=l['db_plan']-3072
    _,_,_,_,_,_,refs,_,_,directory,_=struct.unpack_from('<8s10I',img,plan)
    prior=json.loads((code.base.HERE/'components.json').read_text())
    assert refs==prior['reference_count']+16 and len(img)==prior['efi_bytes']
    assert directory-3072+8*refs<=len(img)
    for site,target in struct.iter_unpack('<II',img[directory-3072:directory-3072+8*refs]):
        assert site+4+struct.unpack_from('<i',img,site-3072)[0]==target
    meta=dict(public_pair_hex=pair.hex(),efi_bytes=len(img),reference_count=refs,
              sealed_normalized_sha256=lab.t.sha(signed[0]),sealed_work_sha256=lab.t.sha(sealed_work),
              catalog_efi_sha256=lab.t.sha(seed),work_sha256=lab.t.sha(work),
              normalized_sha256=lab.t.sha(masks[0]),page_sha256=lab.t.sha(page),
              clock_hz=code.base.HZ,budget_ticks=code.base.BUDGET,diagnostic_offset=code.DIAG,refusal_counter=code.RETRIES,
              rvas={k:v for k,v in l.items() if k.startswith(('disk42_','copy43_','boot43_','work_','ata_'))
                    or k in ('report','mirror_compare','primary_write','db_before_extend','db_after_extend')})
    for name,data in [('banks.bin',page),('work.bin',work),('q35-work.bin',sealed_work),('components.json',(json.dumps(meta,indent=2)+'\n').encode())]:
        dest=code.HERE/name
        if export:
            with dest.open('xb') as file:file.write(data)
        assert dest.read_bytes()==data
        print('PASS',name,len(data),lab.t.sha(data))
    print('PASS developer rebuild, reference count',refs,'all displacements, both role IDs, PC and Q35 timers, signed install refusal')
    return meta
if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    components('--export' in sys.argv)
