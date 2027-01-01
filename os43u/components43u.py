"""Recreate public linked regions with fixture constants. No deployment keys."""
import contextlib,io,json,sys,struct,hashlib
from lab43u import k as j,lab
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
    assert sec['.data'][1]==l['report'] and sec['.data'][0]>=j.ARENA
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
    references('board_poll','dev_find_usb','m_schedule')
    references('j_tick','j_suspend','j_serve')
    references('j_more','j_stream_end','j_suspend')
    references('j_candidate','j_fit','j_suspend')
    for n in range(2):
        references('j_mount','j_root_check','m_init'+str(n))
        for phase in ('disabled','enable'):
            tag='m%d_nv_'%n+phase
            references(tag,tag+'_check','j_suspend')
    references('j_mount','j_root_check','j_spent')
    references('j_serve','j_unmount','j_root_check')
    for k in ['read','spent','extend']:edge(l['j_wire_'+k]-5,'e9','tis_submit')
    references('j_batch','j_advance','j_request',3)
    edge(l['j_doorbell'],'e8','j_nv_submit')
    references('j_feed','j_fetch','nc_sha_block',2)
    references('j_write_page','j_project','j_io',2)
    refs=references('j_commit','j_before_publish','j_io',2)
    assert refs[-1]<references('j_commit','j_before_publish','j_root_check')[0]
    edge(l['j_before_publish'],'e8','j_extend')
    references('j_published','j_slot','j_read')
    references('j_scrub','j_expand','j_stream',3)
    patterns={'j_finish_hash':'48c1e00f480fc8','j_nv_err':'41c787'+j.d(j.D+192)+j.d(0x80000009),
              'j_dispatch':'83bdd800000020','j_bad':'6afb58c3','j_io_ready':'4181bf'+j.d(j.D+192)+'09000000'}
    for k,seq in patterns.items():
        assert text(img,l[k],len(B(seq)))==B(seq)
        edges.append(l[k])
    for key,offset,expected in [
            ('j_dense',7,'4883f8014883d0004805ff0f000048c1e80c'),
            ('j_resume',0,'488ba5'+j.d(j.WORK_SP)),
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
    assert not any(x.startswith('lane') for x in l)
    references('j_dispatch','j_enqueue','m_pool',op='0f83')
    references('m_schedule','n_cfg','j_tick',3)
    references('m_pool','m_schedule','j_arguments',op='e9')
    references('j_nv_wait','j_nv_check','j_suspend')
    references('j_mount','j_root_check','n_dock')
    references('j_mount','j_root_check','o_dock')
    references('j_restore_disk','j_join_mirror','o_dock')
    references('j_restore_disk','j_join_mirror','m_init0')
    references('j_restore_disk','j_join_mirror','j_geometry')
    references('j_restore_disk','j_join_mirror','j_stream',2)
    references('j_restore_disk','j_join_mirror','j_root_check',3)
    references('m_schedule','o_dispatch','o_watch')
    references('m_schedule','o_dispatch','p_watch')
    references('o_promote','o_already','o_off')
    references('j_io','j_redirect','o_promote')
    references('j_detach','j_join','n_off',op='e9')
    references('j_rebuild','j_scrub','m_init1')
    references('j_rebuild','j_primary_pass','j_stream',2)
    references('j_rebuild','j_primary_pass','j_root_check',2)
    references('j_expand','j_x_refused','j_x_attach')
    references('j_x_attach','j_x_ready','j_x_pair0')
    references('j_x_attach','j_x_ready','j_x_pair1')
    for idx,bay in enumerate(('pa','pb','pc','pd')):
        for target in (bay+'_dock','m_init'+str(idx+2)):
            references('j_x_pair0','j_x_return',target)
            references('j_x_restore','j_x_scan',target)
        references('p_ready','u_done',bay+'_off')
    references('j_x_restore','j_x_scan','j_x_clone',4)
    references('j_x_pair0','j_x_return','j_root_check',4)
    references('j_x_clone_page','j_x_copied','j_io',2)
    references('u_loop','m_foreground','j_tick')
    references('j_take_row','j_planned','j_locked')
    for name,hexbytes in [
             ('j_automatic','4183b7'+j.d(j.ELASTIC)+'01'),
             ('o_cap_row','833b00'),('o_cap_done','418b8f'+j.d(j.PAGES)),
             ('o_already','41c787'+j.d(j.ONLINE)+j.d(2)),
             ('o_dock','b800580080'),('o_power_off','49c78708d4120000000000'),
             ('j_recover_ctx','498baf'+j.d(j.CTX)+'8985'+j.d(j.RESULT)),
             ('j_resize','488b85'+j.d(j.IN+40)),
             ('j_stamp64',b'PZFSL001'.hex()),('j_stamp_m',b'PZFSM001'.hex()),
             ('j_stamp_n',b'PZFSN001'.hex()),('j_length_of','8b4308833b02'),
             ('j_map_out','3b4604'),('j_map_in','3b4604'),
             ('j_reserved','8b85'+j.d(j.D+0x3800)),
             ('j_write_row','443b95'+j.d(j.D+0x3738)),
             ('j_read_pair','4181f900020000'),
             ('j_nv_completion','8b078985e0000000'),
             ('j_edit_page','8b85'+j.d(j.JOB+144)),
             ('m_schedule','9c4183bf'+j.d(j.PRIMARY_BAY)),
             ('j_stamp_p',b'PZFSP001'.hex()),('m_loop','4885db'),('m_find','413b8f'+j.d(j.LIMIT)),
             ('n_cfg','baf80c0000ef83c204edc3'),('n_dock','b800600080'),
             ('n_power_on','418b87'+j.d(j.PORT)),
             ('n_power_off','49c78710d4120000000000'),
             ('j_join_mirror','4181bf'+j.d(j.DOCK)+j.d(1)),
             ('j_blank_ok','c785'+j.d(j.NS)+j.d(2))]:
        pos=l[name]
        assert text(img,pos,len(B(hexbytes)))==B(hexbytes),name
        edges.append(pos)
    for i in range(6):
        lo=l['m_init'+str(i)]
        hi=l['m%d_online'%i]
        data=text(img,lo,hi-lo)
        for probe in ('8b8500010000 413b87'+j.d(j.SECOND_MAX if i else j.LIMIT),
                      'c1e004 c784050802000001000000',
                      'c1e00d 488d8405'+j.d(0x5000),'c1e00d 488d8405'+j.d(0x6000),
                      'c1e210 83ca01 89572c','ff8500010000'):
            assert data.count(B(probe))==1
            edges.append(lo+data.index(B(probe)))
        edge(hi-5,'e9','m%d_create'%i)
    volume=text(img,l['j_dispatch'],l['m_limit']-l['j_dispatch'])
    shell=text(img,l['desktop_code'],size)
    assert b'PZNV0038' not in volume
    for op in range(32,55):
        assert B('c785d8000000'+j.d(op)+'6a10596a015a6a3e58cd80') in shell
    assert B('49b89999999999999919') in shell
    for stride in ('416bc648 488db405500e0000','416bc640 498dbc0780050000'):
        probe=B(stride)
        assert shell.count(probe)==1
        edges.append(l['desktop_code']+shell.index(probe)+3)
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
              symbols={k:v for k,v in l.items() if k.startswith(('j_','o_','n_','m_','m0_','m1_','m2_','m3_','m4_','m5_','u_','pc_','pd_','p_','pa_','pb_')) or k in
                       ('desktop_code','desktop_request','nc_sha_block','tis_submit','report','usage38')})
    for name,data in [('volume.bin',volume),('shell.bin',shell),('components.json',(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode())]:
        if write:(HERE/name).write_bytes(data)
        assert (HERE/name).read_bytes()==data
        print('PASS',name,len(data),sha(data))
    print('PASS altered instructions and edges',len(points))

if __name__=='__main__':
    if not __debug__ or sys.argv[1:] not in ([],['--export']):raise SystemExit('use assertions and optional --export')
    export(bool(sys.argv[1:]))
