"""External byte packing and relocations; literal machine instructions only."""
import argparse,hashlib,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='361f0ef9624cdeac97b35eef6df4919ed94fc7bdc7ccb7c42655dec5eae8d105'
def caller(Image):
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def svc(i):
        h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
    # stack: region[0:16], fd[16:20], lifecycle[20:24], response[24:72],
    # sigaction[80:112]. r12=buffer, r13=count, r14d=exit status.
    h('48833c2401');j('0f85','usage')
    h('4881ec80000000 fc 4889e7 31c0 b910000000 f348ab c7442410ffffffff 4531f6')
    # SIGPIPE ignore, report write failure rather than signal termination.
    h('48c744245001000000 bf0d000000 488d742450 31d2 41ba08000000 b80d000000 0f05 4885c0');j('0f88','early_io')
    h('31ff 31f6 31d2');svc(8);h('83f801');j('0f85','early_life')
    h('89442414 4889e7 be01000100');svc(4);h('4885c0');j('0f88','io')
    h('4c8b2424 488d7c2410 31f6');svc(6);h('4885c0');j('0f88','io')
    h('4531ed')
    L('read');h('ba01000100 4c29ea');j('0f84','large')
    h('4881fa00000100');j('0f86','read_size');h('ba00000100')
    L('read_size');h('8b7c2410 4b8d342c');svc(1);h('4885c0');j('0f88','io');j('0f84','eof')
    h('4901c5');j('e9','read')
    L('eof');h('4c89e7 4c89ee');svc(3);h('4885c0');j('0f88','malformed')
    # SHA-256 is the exact R26-A ID 1, result into response+16.
    h('4c896c2418 4889442420 4c89e7 4c89ee 488d542428');svc(9)
    h('85c0');j('0f85','io');j('e9','drain')
    L('large');h('41be02000000');j('e9','drain')
    L('io');h('41be03000000');j('e9','drain')
    L('malformed');h('41be04000000')
    L('drain')
    # derive ownership bits from current record and slot, not assumed success.
    h('8b7c2414 be01000000');j('e8','mask');svc(8);h('83f802');j('0f84','draining')
    h('41be05000000');j('e9','cleanup')
    L('draining');h('89442414')
    L('cleanup');h('488d7c2410');svc(7);h('4885c0');j('0f84','free_region');h('41be05000000')
    L('free_region');h('4889e7');svc(5);h('4885c0');j('0f84','finish');h('41be05000000')
    L('finish');h('8b7c2414 be02000000');j('e8','mask');svc(8);h('83f803');j('0f84','finished');h('41be05000000');j('e9','exit_status')
    L('finished');h('89442414 4585f6');j('0f85','exit_status')
    h('bf01000000 488d742418 ba30000000');svc(2);h('4883f830');j('0f84','exit_status');h('41be03000000')
    L('exit_status');h('4489f7');j('e9','exit')
    L('usage');h('bf01000000');j('e9','exit')
    L('early_io');h('bf03000000');j('e9','exit')
    L('early_life');h('bf05000000')
    L('exit');h('b83c000000 0f05 0f0b')
    # helper sees caller's stack at rsp+8; preserve edi/esi.
    L('mask');h('31d2 48837c240800');j('0f84','mask_fd');h('83ca01')
    L('mask_fd');h('837c2418ff');j('0f84','mask_done');h('83ca02')
    L('mask_done');h('c3')
    return a.finish(),rs


def digest(b):return hashlib.sha256(b).digest()
def entries(raw):
    assert digest(raw).hex()==PIN
    magic,target,n,payload,res=struct.unpack_from('<8s4I',raw)
    assert (magic,target,n,res)==(b'PZCAT01\0',1,20,0)
    pos=24+56*n;assert pos+payload==len(raw);out={}
    for i in range(n):
        id,v,size,al,k,r=struct.unpack_from('<6I',raw,24+56*i)
        b=raw[pos:pos+size];pos+=size
        assert r==0 and digest(b)==raw[24+56*i+24:24+56*(i+1)]
        out[id]=(v,b,al,k)
    assert pos==len(raw);return out

def build(root,out):
    sys.path.insert(0,str(root/'r24a'));from byte_layout import Image
    cat=(root/'r26f/fixtures/lifecycle.pzc').read_bytes();tab=entries(cat)
    app,rs=caller(Image);cs=[(0,0,app,len(app),16,0)]
    for id in (100,101,106,110,111,112,113,114,1):
        v,b,al,k=tab[id];cs.append((id,v,b,len(b),al,k))
    wire=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rs),0,0,len(app),0)+cat+b''.join(
        struct.pack('<6I',id,v,len(b),m,al,k)+digest(b) for id,v,b,m,al,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+app
    exe=subprocess.run([root/'r26a/pz-sdk',PIN],input=wire,check=True,capture_output=True).stdout
    subprocess.run([root/'r25g/pz-core','inspect'],input=exe,check=True,capture_output=True)
    out.mkdir(parents=True,exist_ok=True)
    (out/'text-fingerprint.pzs').write_bytes(wire)
    (out/'text-fingerprint').write_bytes(exe);(out/'text-fingerprint').chmod(0o755)
    print('Text Fingerprint ELF',len(exe),'SHA256',digest(exe).hex())

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=HERE.parent);p.add_argument('--out',type=Path,required=True);o=p.parse_args();build(o.root.resolve(),o.out.resolve())
