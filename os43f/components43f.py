"""Independent layout and instruction checks, without publishing signing material."""
from lab43f import code,prior,sha,struct,tempfile,Path,check_gpt
import json,subprocess,sys,os
HERE=code.HERE
RANGES=[('rear_table',131039,32),('rear_header',131071,1),
        ('front_table',2,32),('front_header',1,1),('pmbr',0,1)]
def inspect(img,s,primary):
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
    for key in ['gpt_bank','gpt_restore','gpt_guard']:
        assert target(s[key+'_site'],b'\xe8')==s[key]
    assert s['gpt_restore_site']==s['chosen'] and s['gpt_guard_site']==s['esp_preflight']+5
    start=s['gpt_crc']
    body=text(start,s['gpt_msg_checked']-start)
    assert body.count(bytes.fromhex('ff5120'))==5 and body.count(bytes.fromhex('ff5118'))==3
    assert body[-10:]==bytes.fromhex('b801000000 4883c438 c3')
    assert target(s['gpt_publish_barrier'],b'\xe8')==s['rel_flush']
    assert target(s['gpt_publish_barrier']+14,b'\xe8')==s['gpt_same']
    assert target(s['gpt_fail']-5,b'\xe9')==s['esp_restore']
    assert target(s['gpt_restore']-5,b'\xe9')==s['rel_write']
    assert img.count(primary)==1
    disk=code.media.make(primary,True)
    check_gpt(disk)
    assert section('.rdata',s['esp_file'],len(primary))==primary
    spans=[]
    for name,lba,n in RANGES:
        site=s['gpt_write_'+name]
        blob=text(site,s['gpt_skip_'+name]-site)
        args=b'\x41\xb8'+struct.pack('<I',lba)+b'\x41\xb9'+struct.pack('<I',n*512)
        assert blob.count(args)==1
        lea=site+blob.index(args)+len(args)
        pointer=target(lea,bytes.fromhex('488d05'))
        assert pointer==s['gpt_'+name] and pointer%512==0
        assert section('.rdata',pointer,n*512)==disk[512*lba:512*(lba+n)]
        assert text(lea+7,11)==bytes.fromhex('4889442420 ff5120 4885c0')
        assert target(lea+18,b'\x0f\x85')==s['gpt_fail']
        assert target(lea+24,b'\xe8')==s['rel_flush']
        assert target(lea+38,bytes.fromhex('488d35'))==pointer
        assert target(s['gpt_skip_'+name]-14,b'\xe8')==s['gpt_same']
        spans.append(dict(name=name,lba=lba,sectors=n,source_rva=pointer,write_site=site,flush_site=lea+24))
    meta=dict(code_rva=start,code_bytes=len(body),sha256=sha(body),unsigned_efi_bytes=len(img),
              spans=spans,symbols={k:v for k,v in s.items() if k.startswith('gpt_')})
    return body,(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()

def build():
    pair,pin=os.urandom(16),os.urandom(32)
    plain,_=code.previous.selector(pair,pin)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        _,k,c=prior.sec.keypair(tmp)
        primary=prior.sec.sign_pe(plain,tmp,k,c)
        subprocess.run([str(prior.sec.TOOLS/'sbverify'),'--cert',str(c),str(tmp/'out.efi')],
                       check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    img,s=code.selector(pair,pin,primary)
    body,meta=inspect(img,s,primary)
    # Reject each altered LBA, length, source, flush and recheck call.
    count=0
    for span in json.loads(meta)['spans']:
        addr=span['flush_site']
        for rva in [addr-34,addr-28,addr-21,addr+1,s['gpt_skip_'+span['name']]-13]:
            changed=bytearray(img)
            changed[rva-3072]^=1
            try:inspect(changed,s,primary)
            except AssertionError:count+=1
            else:raise AssertionError(('changed instruction accepted',rva))
    assert count==25
    return body,meta

def components(export=False):
    if not __debug__:raise RuntimeError('enable assertions')
    result=build()
    assert build()==result
    for name,b in zip(('gpt.bin','components.json'),result):
        if export:(HERE/name).write_bytes(b)
        assert (HERE/name).read_bytes()==b
        print('PASS',name,len(b),sha(b))
    print('PASS PE section flags, three linked calls, five fixed write ranges, 25 altered operands per build')
    return result

if __name__=='__main__':
    assert sys.argv[1:] in ([],['--export'])
    components(len(sys.argv)>1)
