"""External byte and placement checks for the independent signed recovery image."""
import json,os,struct,sys
from lab43e import code,sec,tempfile,Path,sha,subprocess

HERE=code.HERE
PLAN=[('file',3591,21),('directories',3588,3),('fat2',2834,1),('fat1',2080,1),
      ('backup',2054,2),('fsinfo',2049,1),('vbr',2048,1)]

def inspect(image,l,primary):
    pe=struct.unpack_from('<I',image,60)[0]
    assert image[pe:pe+8]==b'PE\0\0\x64\x86\x04\0'
    table=pe+24+struct.unpack_from('<H',image,pe+20)[0]
    sections={}
    for i in range(4):
        name,n,rva,size,offset,_,_,_,_,flags=struct.unpack_from('<8sIIIIIIHHI',image,table+i*40)
        assert offset+size<=len(image) and not rva%4096 and not offset%512
        sections[name.rstrip(b'\0').decode()]=(n,rva,offset,flags)
    assert {k:v[3] for k,v in sections.items()}=={
        '.text':0x60000020,'.rdata':0x40000040,'.data':0xc0000040,'.reloc':0x42000040}
    assert sections['.data'][:2]==(0x350000,l['release_state'])
    def part(section,start,length):
        n,rva,offset,_=sections[section]
        assert rva<=start and start+length<=rva+n
        i=offset+start-rva
        return image[i:i+length]
    def text(start,n):return part('.text',start,n)
    def target(p):
        assert text(p,1)==b'\xe8'
        return p+5+struct.unpack('<i',text(p+1,4))[0]
    start=l['esp_identity']
    stop=l['esp_fail']+10
    body=text(start,stop-start)
    assert body[-10:]==bytes.fromhex('b801000000 4883c438 c3')
    assert body.count(bytes.fromhex('ff5120'))==len(PLAN)
    assert target(l['esp_check_site']+12)==l['esp_preflight']
    assert target(l['chosen'])==l['esp_restore']
    assert target(l['esp_restore']+5)==l['esp_preflight']
    assert part('.rdata',l['esp_file'],10752)==primary.ljust(10752,b'\0')
    assert image.count(primary)==1
    # Reconstruct each transfer from the PE, independently of the layout tool.
    spans=[]
    occupied=set()
    for name,at,n in PLAN:
        site=l['esp_write_'+name]
        end=l['esp_skip_'+name]
        block=text(site,end-site)
        operands=bytes.fromhex('41b8')+struct.pack('<I',at)+bytes.fromhex('41b9')+struct.pack('<I',n*512)
        assert block.count(operands)==2
        for i,(buf,op) in enumerate(((0x190000,'20'),(0x260000,'18'))):
            ptr=buf+(at-2048)*512
            expected=operands+bytes.fromhex('498d87')+struct.pack('<I',ptr)+bytes.fromhex('4889442420 ff51'+op)
            assert block.count(expected)==1
            pos=site+block.index(expected)+len(expected)
            assert text(pos,5)==bytes.fromhex('4885c0 0f85')
            assert pos+9+struct.unpack('<i',text(pos+5,4))[0]==l['esp_fail']
            if i==0:
                assert target(pos+9)==l['rel_flush']
                flush=pos+9
            else:assert pos>flush
        assert 2048<=at and at+n<=3612 and not occupied.intersection(range(at,at+n))
        occupied.update(range(at,at+n))
        spans.append(dict(name=name,lba=at,sectors=n,write_site_rva=site,flush_call_rva=flush))
    assert len(occupied)==30
    meta=dict(extension_start_rva=start,extension_bytes=len(body),extension_sha256=sha(body),
              unsigned_medium_efi_bytes=len(image),scratch_end=0x350000,
              sectors=len(occupied),spans=spans,
              symbols={k:v for k,v in l.items() if k.startswith('esp_')})
    return body,(json.dumps(meta,indent=2,sort_keys=True)+'\n').encode()

def build():
    pair,pin=os.urandom(16),os.urandom(32)
    base,_=code.previous.selector(pair,pin)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        _,k,c=sec.keypair(tmp)
        primary=sec.sign_pe(base,tmp,k,c)
        subprocess.run([str(sec.TOOLS/'sbverify'),'--cert',str(c),str(tmp/'out.efi')],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    image,l=code.selector(pair,pin,primary)
    assert (image,l)==code.selector(pair,pin,primary)
    for params in [(pair,pin,base),(pair,pin,primary[:-1]),(pair,os.urandom(32),primary),
                   (os.urandom(16),pin,primary),(pair,pin[:31],primary)]:
        try:code.selector(*params)
        except ValueError:continue
        raise AssertionError('invalid packaging input accepted')
    result=inspect(image,l,primary)
    pos=image.index(bytes.fromhex('41b8070e000041b9002a0000'),l['esp_write_file']-3072)
    damaged=bytearray(image)
    damaged[pos+2]^=1
    try:inspect(damaged,l,primary)
    except AssertionError:return result
    raise AssertionError('changed write LBA accepted')

def components(export=False):
    if not __debug__:raise RuntimeError('enable assertions')
    result=build()
    assert build()==result
    for name,body in zip(('restore.bin','components.json'),result):
        if export:(HERE/name).write_bytes(body)
        assert (HERE/name).read_bytes()==body
        print('PASS',name,len(body),sha(body))
    print('PASS independent signatures, two builds, PE sections, seven writes and readbacks, six negative controls')

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--export'])
    components(len(sys.argv)>1)
