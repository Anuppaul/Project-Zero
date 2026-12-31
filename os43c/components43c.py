"""Rebuild and inspect the public release-device page without shipping lab keys."""
from lab43c import lab,code
import json,os,struct,sys

def components(export=False):
    mod,_=lab.packages()
    public=json.loads((code.HERE.parent/'os43/components.json').read_text())
    pair=bytes.fromhex(public['public_pair_hex'])
    masks=[]
    for port in (52000,53000):
        cfg=lab.wire39.configuration('10.0.2.15/24','10.0.2.2','10.0.2.2','10.0.2.2',port,port+1)
        key=os.urandom(16)
        old,labels=code.legacy(mod,cfg,key,pair)
        assert lab.t.sha(lab.net39.template(old,labels,cfg,key))==public['developer']['normalized_sha256']
        sealed,symbols=code.image(mod,cfg,key,pair,True)
        assert lab.t.sha(lab.net39.template(sealed,symbols,cfg,key))==public['sealed']['normalized_sha256']
        img,l=code.image(mod,cfg,key,pair)
        assert code.image(mod,cfg,key,pair)==(img,l)
        masks.append(lab.net39.template(img,l,cfg,key))
    assert masks[0]==masks[1]
    start=l['disk42_probe']-3072
    page=img[start:start+4096]
    assert l['db_plan']-start-3072==4096
    assert img[l['boot43_flush']-3072:l['boot43_flush']-3065]==bytes.fromhex('66baf701 b0e7 ee')
    assert bytes.fromhex('b900001000 66baf603') not in page
    for role,name in enumerate(('disk42_','copy43_')):
        off=l[name+'probe']-3072
        assert img[off+10:off+14]==b'ATAC'
        assert struct.unpack_from('<I',img,off+18)[0]==role
        assert bytes.fromhex('66baf601 b0%02x ee'%(160+16*role)) in img[off:off+256]
        assert page.count(code.prior.claim(pair,bool(role)))==1
        seq=img[l[name+'wait']-3072:l[name+'bad']-3072]
        assert seq.count(bytes.fromhex('66ba08b0 ed 25ffffff00'))==2
        assert seq.count(bytes.fromhex('41817b18')+struct.pack('<I',code.BUDGET))==1
    plan=l['db_plan']-3072
    _,_,_,_,_,_,refs,_,_,directory,_=struct.unpack_from('<8s10I',img,plan)
    for site,target in struct.iter_unpack('<II',img[directory-3072:directory-3072+8*refs]):
        assert site+4+struct.unpack_from('<i',img,site-3072)[0]==target
    meta=dict(public_pair_hex=pair.hex(),efi_bytes=len(img),reference_count=refs,
              normalized_sha256=lab.t.sha(masks[0]),page_sha256=lab.t.sha(page),
              clock_hz=code.HZ,budget_ticks=code.BUDGET,diagnostic_offset=code.DIAG,
              rvas={k:v for k,v in l.items() if k.startswith(('disk42_','copy43_','boot43_'))
                    or k in ('report','mirror_compare','primary_write','db_before_extend','db_after_extend')})
    for name,data in [('banks.bin',page),('components.json',(json.dumps(meta,indent=2)+'\n').encode())]:
        dest=code.HERE/name
        if export:
            with dest.open('xb') as file:file.write(data)
        assert dest.read_bytes()==data
        print('PASS',name,len(data),lab.t.sha(data))
    print('PASS developer rebuild, reference count',refs,'all displacements, both role IDs, unchanged signed profile')
    return meta
if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    components('--export' in sys.argv)
