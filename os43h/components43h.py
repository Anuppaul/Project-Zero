"""Independent PE32+ geometry, reference, permission and write-site checks."""
import os,struct,subprocess,json,sys
from lab43h import code,Path,tempfile,sec,sha
HERE=code.HERE
U=lambda x:struct.pack('<I',x)
B=bytes.fromhex
PLAN=[('stage',100000,1),('bank',100016,3072),('files',3588,24),
      ('fat2',2834,1),('fat1',2080,1),('backup',2054,2),('volume',2048,2),
      ('rear',None,33),('front',1,33),('pmbr',0,1),('publish',100000,1)]

def sections(img):
    pe=struct.unpack_from('<I',img,60)[0]
    assert img[pe:pe+8]==B('5045000064860400')
    table=pe+24+struct.unpack_from('<H',img,pe+20)[0]
    result={}
    for i in range(4):
        name,n,rva,size,off,_,_,_,_,flags=struct.unpack_from('<8sIIIIIIHHI',img,table+i*40)
        assert off+size<=len(img) and not off%512 and not rva%4096
        result[name.rstrip(b'\0').decode()]=(n,rva,off,flags)
    assert {k:v[-1] for k,v in result.items()}=={
        '.text':0x60000020,'.rdata':0x40000040,'.data':0xc0000040,'.reloc':0x42000040}
    assert result['.text'][1:3]==(4096,1024)
    return result

def text(img,at,n):return img[at-3072:at-3072+n]
def dest(img,at,op):
    op=B(op)
    assert text(img,at,len(op))==op
    p=at+len(op)
    return p+4+struct.unpack('<i',text(img,p,4))[0]

def inspect(img,s,n):
    secmap=sections(img)
    assert secmap['.data'][:2]==(0x350000,s['release_state'])
    def at(addr,length):return text(img,addr,length)
    def ref(addr,op):return dest(img,addr,op)
    assert at(s['release_marker'],16)==b'PZLIVE43'+struct.pack('<Q',n-1)
    assert at(s['copy_marker'],16)==b'PZCOPY43'+struct.pack('<Q',131071)
    assert s['h_last']==s['release_marker']+8
    for label in ('h_scan','h_recheck'):
        assert at(s[label],4)==B('4d8b4a18') and ref(s[label]+4,'4c3b0d')==s['h_last']
    assert ref(s['h_scan']+11,'0f84')==s['h_candidate']
    assert ref(s['h_plan_site']+8,'488b15')==s['h_last']
    assert ref(s['h_plan_site']+15,'e8')==s['h_plan']
    assert ref(s['g_engine_link']+2,'e8')==s['g_replace']
    assert ref(s['h_read_bounds']+44,'483b05')==s['h_last']
    assert at(s['h_tail'],11)==B('49c787500e0000')+U(103088)
    assert ref(s['h_tail_ok']-5,'e9')==s['h_chunk']
    assert at(s['h_plan']+27,10)==B('48b8')+struct.pack('<Q',(1<<54)-2)
    for name,offset in [('part_pmbr',0x320000),('part_front',0x320200),('part_rear',0x324400)]:
        assert s[name]==s['release_state']+offset
        assert secmap['.rdata'][1]<=s['template_'+name]<s['release_state']
    for i in range(4):
        p=s['h_rear_'+str(i)]
        assert at(p,7)==B('4d8b87580e0000')
        assert ref(p+7,'4c8b0d')==s['h_last']
        assert at(p+14,7)==B('4983e920 4d39c8') and ref(p+21,'0f85')==s['g_fail']
        assert at(p+27,6)==B('41b900420000')
    spans=[]
    for name,lba,sectors in PLAN:
        pos=s['g_write_'+name]
        assert at(pos,8)==B('498b4f10 418b5718')
        if lba is None:
            assert pos+8==s['h_rear_2'] and pos+96==s['h_rear_3']
            lea=pos+41
            read=pos+129
        else:
            args=B('41b8')+U(lba)+B('41b9')+U(sectors*512)
            assert at(pos+8,12)==at(pos+75,12)==args
            lea=pos+20
            read=pos+87
        if name=='bank':
            assert at(lea,7)==B('498d8700200000') and at(read+21,7)==B('498dbf00200000')
        else:
            source={'stage':'pending','publish':'release_marker'}.get(name,'part_'+name)
            assert ref(lea,'488d05')==ref(read+21,'488d3d')==s[source]
        assert at(lea+7,11)==B('4889442420 ff5120 4885c0')
        assert ref(lea+18,'0f85')==ref(lea+32,'0f85')==s['g_fail']
        assert ref(lea+24,'e8')==s['g_barrier']
        assert ref(read,'e8')==s['g_read'] and ref(read+8,'0f85')==s['g_fail']
        assert at(read+28,8)==B('b9')+U(sectors*64)+B('f348a7')
        assert ref(read+36,'0f85')==s['g_fail']
        spans.append(dict(name=name,lba=lba if lba is not None else 'LastBlock - 32',
                          sectors=sectors,request=pos,pointer=lea,barrier=lea+24,read=read))
    return spans

def build(n):
    pair,pin,catalog=os.urandom(16),os.urandom(32),os.urandom(32)
    primary,ps=code.primary(pair,pin,n)
    sections(primary)
    scan=text(primary,ps['rel_scan_loop'],ps['rel_scan_done']-ps['rel_scan_loop'])
    assert text(primary,ps['h_last'],8)==struct.pack('<Q',n-1)
    sites=[]
    for start,end in [('rel_scan_loop','rel_scan_next'),('rel_read','rel_io_bad_read'),('rel_write','rel_io_bad_write')]:
        region=text(primary,ps[start],ps[end]-ps[start])
        p=ps[start]+region.index(B('4d8b4a18 4c3b0d'))
        assert dest(primary,p+4,'4c3b0d')==ps['h_last']
        sites.append(p)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        _,k,c=sec.keypair(tmp)
        signed=sec.sign_pe(primary,tmp,k,c)
        subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(c),str(tmp/'out.efi')],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    img,s=code.selector(pair,pin,signed,catalog,0x5254000000000000|n,n)
    spans=inspect(img,s,n)
    start=s['g_scan']
    body=text(img,start,s['h_end']-start)
    assert body.count(B('ff5120'))==11 and not {'try_bank','rel_write','repair_write'}.intersection(s)
    tests=[s['h_plan_site']+16,s['h_read_bounds']+47,s['h_recheck']+7,s['h_tail']+7,
           s['h_rear_0']+17,s['h_rear_1']+17,s['h_plan']+29,s['h_scan']+7]
    for op in spans:
        tests.extend([op['request']+10,op['pointer']-4,op['pointer']+3,op['barrier']+1,op['read']+1,op['read']+38])
    assert len(set(tests))==74
    for pos in tests:
        mutated=bytearray(img)
        mutated[pos-3072]^=1
        try:inspect(mutated,s,n)
        except AssertionError:continue
        raise AssertionError(('accepted operand change',pos))
    meta=dict(first=start,bytes=len(body),sha256=sha(body),unsigned_efi=len(img),
              ordinary_scan=ps['rel_scan_loop'],ordinary_checks=sites,ordinary_sha256=sha(scan),spans=spans,
              symbols={k:v for k,v in s.items() if k.startswith(('h_','template_'))})
    return body,scan,(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()

def components(export=False):
    if not __debug__:raise RuntimeError('enable assertions')
    result=build(131072)
    assert result==build((1<<32)+196613)
    for name,b in zip(('replace.bin','scan.bin','components.json'),result):
        if export:(HERE/name).write_bytes(b)
        assert (HERE/name).read_bytes()==b
        print('PASS',name,len(b),sha(b))
    print('PASS two independent capacities, three ordinary geometry sites, eleven writes and 74 mutations per build')
    return result

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--export'])
    components(len(sys.argv)>1)
