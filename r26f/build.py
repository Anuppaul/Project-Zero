"""External literal byte layout and relocation only. No instruction generation."""
import argparse,hashlib,struct,subprocess,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PIN='f70b9fe405ebe9413542caf6fd8e852c3a3368b070a38200d5ff8f933bedbb8c'

def components(Image):
    # Native syscall ABI: x86-64, Linux (rcx/r11 clobbered).
    a=Image();h,L,j=a.h,a.label,a.rel
    # 110: region_acquire(record*, u64 size). Owner record is {addr,len}.
    h('4885ff');j('0f84','invalid')
    h('4885f6');j('0f84','invalid')
    h('4881fe00001000');j('0f87','invalid')
    h('48833f00');j('0f85','busy')
    h('48837f0800');j('0f85','busy')
    h('53 4889fb 31ff ba03000000 41ba22000000 49c7c0ffffffff 4531c9 b809000000 0f05')
    # mmap(NULL,size,RW,PRIVATE|ANONYMOUS,-1,0), store only on success.
    h('483d01f0ffff');j('0f83','ret')
    h('488903 48897308 31c0')
    L('ret');h('5b c3')
    L('invalid');h('48c7c0eaffffff c3')
    L('busy');h('48c7c0f0ffffff c3')
    acquire=a.finish()
    # 111: region_release(record*). Empty idempotent; keep record on failure.
    a=Image();h,L,j=a.h,a.label,a.rel
    h('4885ff');j('0f84','invalid')
    h('4989f8 488b07 488b7708 4885c0');j('0f85','nonempty')
    h('4885f6');j('0f85','invalid');h('31c0 c3')
    L('nonempty');h('4885f6');j('0f84','invalid')
    h('4881fe00001000');j('0f87','invalid')
    h('a9ff0f0000');j('0f85','invalid')
    h('4889c2 4801f2');j('0f82','invalid')
    h('4889c7 b80b000000 0f05 4885c0');j('0f85','done')
    h('49c70000000000 49c7400800000000')
    L('done');h('c3')
    L('invalid');h('48c7c0eaffffff c3')
    release=a.finish()
    # 112: fd_acquire(slot*, i32 borrowed_fd), independent CLOEXEC duplicate >=3.
    a=Image();h,L,j=a.h,a.label,a.rel
    h('4885ff');j('0f84','invalid')
    h('833fff');j('0f85','busy')
    h('85f6');j('0f88','badfd')
    h('4989f8 89f7 be06040000 ba03000000 b848000000 0f05 4885c0');j('0f88','done')
    h('418900 31c0')
    L('done');h('c3')
    L('invalid');h('48c7c0eaffffff c3')
    L('busy');h('48c7c0f0ffffff c3')
    L('badfd');h('48c7c0f7ffffff c3')
    fdacq=a.finish()
    # 113: fd_release(slot*). Linux close may return error after releasing
    # descriptor; clear before close and NEVER retry. -1 is already empty.
    a=Image();h,L,j=a.h,a.label,a.rel
    h('4885ff');j('0f84','invalid')
    h('8b07 83f8ff');j('0f84','empty')
    h('83f803');j('0f8c','invalid')
    h('c707ffffffff 89c7 b803000000 0f05 c3')
    L('empty');h('31c0 c3')
    L('invalid');h('48c7c0eaffffff c3')
    fdrel=a.finish()
    # 114: lifecycle(state,event,owned_mask). Pure checked transition.
    a=Image();h,L,j=a.h,a.label,a.rel
    h('83ff03');j('0f87','invalid')
    h('83fe02');j('0f87','invalid')
    h('83fa03');j('0f87','invalid')
    h('85f6');j('0f85','not_start')
    h('85ff');j('0f85','invalid')
    h('85d2');j('0f85','busy')
    h('b801000000 c3')
    L('not_start');h('83fe01');j('0f85','finish')
    h('83ff03');j('0f84','invalid')
    h('b802000000 c3')
    L('finish');h('83ff02');j('0f82','invalid')
    h('85d2');j('0f85','busy')
    h('b803000000 c3')
    L('invalid');h('b8eaffffff c3')
    L('busy');h('b8f0ffffff c3')
    life=a.finish()
    return [(i,1,b,16,0) for i,b in zip(range(110,115),(acquire,release,fdacq,fdrel,life))]

def caller(Image):
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def svc(i):
        h('e8');rs.append((0,len(a.b),i,0,1,0));h('00000000')
    # stack: region[0:16], fd[16:20], lifecycle[20:24], response[24:48],
    # sigaction[48:80]. r12=buffer, r13=count, r14d=exit status.
    h('48833c2401');j('0f85','usage')
    h('4883ec60 fc 4889e7 31c0 b90c000000 f348ab c7442410ffffffff 4531f6')
    # SIGPIPE ignore, report write failure rather than signal termination.
    h('48c744243001000000 bf0d000000 488d742430 31d2 41ba08000000 b80d000000 0f05 4885c0');j('0f88','early_io')
    h('31ff 31f6 31d2');svc(8);h('83f801');j('0f85','early_life')
    h('89442414 4889e7 be01000100');svc(4);h('4885c0');j('0f88','io')
    h('4c8b2424 488d7c2410 31f6');svc(6);h('4885c0');j('0f88','io')
    h('4531ed')
    L('read');h('ba01000100 4c29ea');j('0f84','large')
    h('4881fa00000100');j('0f86','read_size');h('ba00000100')
    L('read_size');h('8b7c2410 4b8d342c');svc(1);h('4885c0');j('0f88','io');j('0f84','eof')
    h('4901c5');j('e9','read')
    L('eof');h('4c89e7 4c89ee');svc(3);h('4885c0');j('0f88','malformed')
    h('4c896c2418 4889442420 31c0 31c9 4d85ed');j('0f84','counted')
    L('count');h('41803c0c0a');j('0f85','next');h('48ffc0')
    L('next');h('48ffc1 4c39e9');j('0f82','count')
    L('counted');h('4889442428');j('e9','drain')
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
    h('bf01000000 488d742418 ba18000000');svc(2);h('4883f818');j('0f84','exit_status');h('41be03000000')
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
def parse_catalog(raw):
    assert digest(raw).hex()==PIN
    magic,target,n,payload,reserved=struct.unpack_from('<8s4I',raw)
    assert (magic,target,n,reserved)==(b'PZCAT01\0',1,15,0)
    pos=24+56*n;assert pos+payload==len(raw);out=[]
    for i in range(n):
        id,v,size,align,k,r=struct.unpack_from('<6I',raw,24+56*i)
        b=raw[pos:pos+size];pos+=size
        assert r==0 and digest(b)==raw[24+56*i+24:24+56*(i+1)]
        out.append((id,v,b,align,k))
    assert pos==len(raw);return out

def catalog(entries):
    payload=b''.join(x[2] for x in entries)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(entries),len(payload),0)+b''.join(
        struct.pack('<6I',i,v,len(b),al,k,0)+digest(b) for i,v,b,al,k in entries)+payload

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=HERE.parent);p.add_argument('--prior',type=Path,default=HERE.parent/'r26e/fixtures/gui.pzc');p.add_argument('--out',type=Path,required=True);o=p.parse_args()
    root=o.root.resolve();sys.path.insert(0,str(root/'r24a'));from byte_layout import Image
    entries=parse_catalog(o.prior.read_bytes());new=components(Image);entries+=new;cat=catalog(entries);tab={i:(v,b,al,k) for i,v,b,al,k in entries}
    app,rs=caller(Image);cs=[(0,0,app,len(app),16,0)]
    for i in (100,101,106,110,111,112,113,114):
        v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
    wire=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rs),0,0,len(app),0)+cat+b''.join(
        struct.pack('<6I',i,v,len(b),m,al,k)+digest(b) for i,v,b,m,al,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+app
    exe=subprocess.run([root/'r26a/pz-sdk',digest(cat).hex()],input=wire,check=True,capture_output=True).stdout
    subprocess.run([root/'r25g/pz-core','inspect'],input=exe,check=True,capture_output=True)
    o.out.mkdir(parents=True,exist_ok=True)
    for name,data in [('lifecycle.pzc',cat),('text-summary.pzs',wire),('text-summary',exe)]+[(f'{i}.bin',b) for i,v,b,al,k in new]+[(f'{i}.hex',(b.hex()+'\n').encode()) for i,v,b,al,k in new]:
        (o.out/name).write_bytes(data)
    (o.out/'text-summary').chmod(0o755)
    print('components',[(i,len(b)) for i,v,b,al,k in new],'ELF',len(exe),'catalog',digest(cat).hex())
if __name__=='__main__':main()
