"""Recreate public linked regions with fixture constants. No deployment keys."""
import contextlib,io,json,sys,struct,hashlib
from lab43l import k as j,lab
from components43h import sections,text,dest
HERE=j.HERE
B=bytes.fromhex
def sha(v):return hashlib.sha256(v).hexdigest()
def build(n=196613,eui=0x5254000000000004,pair=bytes([2])*16):
    with contextlib.redirect_stdout(io.StringIO()),j.resident(n,eui):
        # Only the PE layout uses placeholder network inputs.
        img,l=lab.native.image(lab.packages()[0],bytes(24),bytes([3])*16,pair,True)
    return img,l,j.abi.w.Loader.pages*4096

def inspect(img,l,size):
    sec=sections(img)
    assert sec['.data'][1]==l['report'] and sec['.data'][0]>=j.abi.LIMIT
    assert sec['.text'][1]<=l['j_dispatch']<l['j_limit']<l['desktop_code']
    assert l['desktop_code']+size<=sum(sec['.text'][:2]) and size<=12*4096
    edges=[]
    def edge(at,op,target):
        assert dest(img,at,op)==l[target],(at,target)
        edges.append(at+len(B(op)))
    def references(lo,hi,target,count=1,op='e8'):
        hits=[p for p in range(l[lo],l[hi]) if text(img,p,len(B(op)))==B(op) and dest(img,p,op)==l[target]]
        assert len(hits)==count,(lo,hi,target,hits)
        for p in hits:edge(p,op,target)
        return hits
    edge(l['db_request'],'e9','ui_denied')
    references('desktop_request','app_notification','j_dispatch',op='0f84')
    edge(l['j_dispatch']+7,'0f82','desktop_file')
    references('board_poll','dev_find_usb','j_tick')
    references('j_tick','j_suspend','j_serve')
    references('j_more','j_stream_end','j_suspend')
    references('j_candidate','j_fit','j_suspend')
    for tag in ('j_nv_wait','j_nv_disabled','j_nv_enable'):
        references(tag,tag+'_check','j_suspend')
    references('j_mount','j_root_check','j_nv_init')
    references('j_mount','j_root_check','j_spent')
    references('j_serve','j_unmount','j_root_check')
    for k in ['read','spent','extend']:edge(l['j_wire_'+k]-5,'e9','tis_submit')
    references('j_batch','j_advance','j_request',3)
    edge(l['j_submit'],'e9','j_nv_submit')
    references('j_feed','j_fetch','nc_sha_block',2)
    references('j_write_page','j_project','j_io',2)
    refs=references('j_commit','j_before_publish','j_io',2)
    assert refs[-1]<references('j_commit','j_before_publish','j_root_check')[0]
    edge(l['j_before_publish'],'e8','j_extend')
    references('j_published','j_slot','j_read')
    references('j_scrub','j_end','j_stream',3)
    patterns={'j_finish_hash':'48c1e00f480fc8','j_nv_err':'4183a7'+j.d(j.ACTIVE)+'fe',
              'j_dispatch':'83bdd800000020','j_bad':'6afb58c3','j_io_ready':'4181bf'+j.d(j.D+192)+'09000000'}
    for k,seq in patterns.items():
        assert text(img,l[k],len(B(seq)))==B(seq)
        edges.append(l[k])
    for key,offset,expected in [
            ('j_dense',7,'4883f8014883d0004805ff0f000048c1e80c'),
            ('j_resume',0,'498ba7'+j.d(j.WORK_SP)),
            ('j_park',0,'498ba7'+j.d(j.HOST_SP)),
            ('j_suspend',0,'9c'+j.PUSH),
            ('j_cancelled',0,'6a8358c3')]:
        p=l[key]+offset
        assert text(img,p,len(B(expected)))==B(expected),key
        edges.append(p)
    for pos,key in [(75,0x149),(78,0x151)]:
        at=l['usage38']+pos*2
        assert text(img,at,2)==struct.pack('<H',key)
        edges.append(at)
    assert l['lane2_dispatch']==l['j_limit']
    references('j_dispatch','j_enqueue','lane2_dispatch',op='0f83')
    references('board_poll','dev_find_usb','lane2_tick')
    references('lane2_tick','lane2_suspend','lane2_serve')
    references('lane2_more','lane2_stream_end','lane2_suspend')
    references('lane2_commit','lane2_before_publish','lane2_io',2)
    edge(l['lane2_before_publish'],'e8','lane2_extend')
    edge(l['lane2_submit'],'e9','lane2_nv_submit')
    for n,stem in enumerate(('j_','lane2_')):
        for name,delta,hexbytes in [
             ('resume',0,'498ba7'+j.d(j.WORK_SP+n*j.STRAND)),
             ('resize',0,'498b87'+j.d(j.IN+40+n*j.STRAND)),
             ('stamp64',0,b'PZFSL001'.hex()),
             ('request',17,'bb'+j.d(1+n)),
             ('length_of',0,'8b4308833b02'),
             ('nv_completion',0,'4183a7'+j.d(j.ACTIVE)+('fe' if n==0 else 'fd')),
             ('edit_page',0,'418b87'+j.d(j.JOB+144+n*j.STRAND))]:
            pos=l[stem+name]+delta
            assert text(img,pos,len(B(hexbytes)))==B(hexbytes),(name,text(img,pos,12).hex())
            edges.append(pos)
        if n:
            for name in ('nv_wait','nv_disabled','nv_enable'):
                references(stem+name,stem+name+'_check',stem+'suspend')
    volume=text(img,l['j_dispatch'],l['lane2_limit']-l['j_dispatch'])
    shell=text(img,l['desktop_code'],size)
    assert b'PZNV0038' not in volume
    for op in range(32,50):
        assert B('c785d8000000'+j.d(op)+'6a10596a015a6a3e58cd80') in shell
    assert B('49b89999999999999919') in shell
    scale=B('39c80f47c1ba7e010000f7e2f7f1')
    assert shell.count(scale)==1
    edges.append(l['desktop_code']+shell.index(scale)+10)
    assert text(img,l['j_resize']+7,1)!=B('3d')
    return volume,shell,sorted(set(edges))

def export(write):
    img,l,size=build()
    volume,shell,points=inspect(img,l,size)
    for p in points:
        changed=bytearray(img)
        changed[p-3072]^=1
        try:inspect(changed,l,size)
        except AssertionError:continue
        raise AssertionError(p)
    meta=dict(sectors=196613,eui=0x5254000000000004,pair=(bytes([2])*16).hex(),unsigned_bytes=len(img),
              volume_sha256=sha(volume),shell_sha256=sha(shell),changed_bytes_rejected=points,
              symbols={k:v for k,v in l.items() if k.startswith(('j_','lane2_')) or k in
                       ('desktop_code','desktop_request','nc_sha_block','tis_submit','report','usage38')})
    for name,data in [('volume.bin',volume),('shell.bin',shell),('components.json',(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode())]:
        if write:(HERE/name).write_bytes(data)
        assert (HERE/name).read_bytes()==data
        print('PASS',name,len(data),sha(data))
    print('PASS altered instructions and edges',len(points))

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--export']):raise SystemExit('use assertions and optional --export')
    export(bool(sys.argv[1:]))
