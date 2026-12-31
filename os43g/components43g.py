"""Independent PE, call target, disk extent and mutation checks."""
import os,struct,subprocess,json,sys
from lab43g import code,Path,tempfile,sec,sha,lab
from lab43f import check_gpt
HERE=code.HERE
RANGES=[('stage',100000,1),('bank',100016,3072),('files',3588,24),
        ('fat2',2834,1),('fat1',2080,1),('backup',2054,2),('volume',2048,2),
        ('rear',131039,33),('front',1,33),('pmbr',0,1),('publish',100000,1)]

def inspect(img,s,disk,pending):
    pe=struct.unpack_from('<I',img,60)[0]
    assert img[pe:pe+8]==b'PE\0\0\x64\x86\x04\0'
    table=pe+24+struct.unpack_from('<H',img,pe+20)[0]
    sections={}
    for i in range(4):
        name,n,rva,size,off,_,_,_,_,flags=struct.unpack_from('<8sIIIIIIHHI',img,table+i*40)
        assert off+size<=len(img) and not off%512 and not rva%4096
        sections[name.rstrip(b'\0').decode()]=(n,rva,off,flags)
    assert {k:v[-1] for k,v in sections.items()}=={
        '.text':0x60000020,'.rdata':0x40000040,'.data':0xc0000040,'.reloc':0x42000040}
    assert sections['.data'][0]==0x350000
    def section(section,rva,size):
        n,base,off,_=sections[section]
        assert base<=rva and rva+size<=base+n
        p=off+rva-base
        return img[p:p+size]
    def text(rva,size):return section('.text',rva,size)
    def target(site,op):
        assert text(site,len(op))==op
        disp=site+len(op)
        return disp+4+struct.unpack('<i',text(disp,4))[0]
    assert target(s['g_scan_link'],b'\xe8')==s['check_rescue']
    assert target(s['check_rescue'],b'\xe9')==s['g_scan']
    assert target(s['g_engine_link']+2,b'\xe8')==s['g_replace']
    assert not {'try_bank','repair_write','rel_write'}.intersection(s)
    assert target(s['g_barrier']+5,b'\xe8')==s['g_target']
    assert target(s['g_barrier']+19,b'\xe8')==s['rel_flush']
    start=s['g_scan']
    body=text(start,s['g_end']-start)
    assert body.count(bytes.fromhex('ff5120'))==11
    assert body[-10:]==bytes.fromhex('b8ffffffff 4883c438 c3')
    spans=[]
    for name,lba,n in RANGES:
        site=s['g_write_'+name]
        args=b'\x41\xb8'+struct.pack('<I',lba)+b'\x41\xb9'+struct.pack('<I',n*512)
        assert text(site,20)==bytes.fromhex('498b4f10 418b5718')+args
        if name=='bank':
            assert text(site+20,7)==bytes.fromhex('498d8700200000')
            assert text(site+108,7)==bytes.fromhex('498dbf00200000')
            origin='authenticated bank at scratch + 8192'
        else:
            origin=target(site+20,bytes.fromhex('488d05'))
            key={'stage':'pending','publish':'release_marker'}.get(name,'part_'+name)
            assert origin==s[key]==target(site+108,bytes.fromhex('488d3d'))
            section_name='.text' if name=='publish' else '.rdata'
            expected=pending if name=='stage' else disk[lba*512:(lba+n)*512]
            assert section(section_name,origin,n*512)==expected
        assert text(site+27,11)==bytes.fromhex('4889442420 ff5120 4885c0')
        assert target(site+38,b'\x0f\x85')==s['g_fail']
        assert target(site+44,b'\xe8')==s['g_barrier']
        assert target(site+52,b'\x0f\x85')==s['g_fail']
        assert text(site+58,17)==bytes.fromhex('498dbf00001900 31c0 b9')+struct.pack('<I',64*n)+bytes.fromhex('f348ab')
        assert text(site+75,12)==args and target(site+87,b'\xe8')==s['g_read']
        assert target(site+95,b'\x0f\x85')==s['g_fail']
        assert text(site+101,7)==bytes.fromhex('498db700001900')
        assert text(site+115,8)==b'\xb9'+struct.pack('<I',n*64)+bytes.fromhex('f348a7')
        assert target(site+123,b'\x0f\x85')==s['g_fail']
        spans.append(dict(name=name,lba=lba,sectors=n,source=origin,write_site=site,
                          barrier_call=site+44,read_call=site+87))
    meta=dict(code_rva=start,code_bytes=len(body),sha256=sha(body),unsigned_efi_bytes=len(img),
              spans=spans,symbols={k:v for k,v in s.items() if k.startswith('g_')})
    return body,(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()

def build():
    pair,pin,cat=os.urandom(16),os.urandom(32),os.urandom(32)
    eui=int.from_bytes(os.urandom(8),'big')
    plain,_=code.prev.selector(pair,pin)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        _,k,c=sec.keypair(tmp)
        primary=sec.sign_pe(plain,tmp,k,c)
        subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(c),str(tmp/'out.efi')],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    img,s=code.selector(pair,pin,primary,cat,eui)
    disk=code.media.make(primary,True)
    disk[51200000:51200512]=lab.native.claim(pair,False)
    check_gpt(disk)
    coverage=bytearray(131072)
    for lba,n in [*code.gaps(),*((lba,n) for _,lba,n in RANGES[:-1])]:
        assert not any(coverage[lba:lba+n])
        coverage[lba:lba+n]=bytes([1])*n
    assert len(coverage)==131072 and all(coverage)
    pending=code.policy(pair,pin,primary,cat,eui)['pending']
    result=inspect(img,s,disk,pending)
    count=0
    for span in json.loads(result[1])['spans']:
        for offset in (10,16,23,45,88,124):
            changed=bytearray(img)
            changed[span['write_site']+offset-3072]^=1
            try:inspect(changed,s,disk,pending)
            except AssertionError:count+=1
            else:raise AssertionError(('changed operand accepted',span['name'],offset))
    assert count==66
    return result

def components(export=False):
    if not __debug__:raise RuntimeError('enable assertions')
    result=build()
    assert build()==result
    for name,b in zip(('replace.bin','components.json'),result):
        if export:(HERE/name).write_bytes(b)
        assert (HERE/name).read_bytes()==b
        print('PASS',name,len(b),sha(b))
    print('PASS two independent profiles, PE permissions, 131072 sectors, eleven writes, 66 altered operands per build')
    return result

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--export'])
    components(len(sys.argv)>1)
