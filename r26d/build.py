"""External byte packing and explicit relocation only; no instruction generation."""
import argparse
import hashlib
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIN = 'b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c'

def digest(b):
    return hashlib.sha256(b).digest()

def component(Image):
    a = Image()
    h, L, j = a.h, a.label, a.rel
    # SysV rdi=bytes, rsi=length. rax=count; caller-saved registers only.
    h('4881fe00000100'); j('0f87','range')
    h('31c0 4885f6'); j('0f84','done')
    h('4885ff'); j('0f84','range')
    h('4989fa 4901f2'); j('0f82','range')
    L('loop')
    h('0fb60f 80f97f'); j('0f86','ascii')
    h('80f9c2'); j('0f82','invalid')
    h('ba02000000 80f9df'); j('0f86','width')
    h('ba03000000 80f9ef'); j('0f86','width')
    h('ba04000000 80f9f4'); j('0f87','invalid')
    L('width')
    h('4839d6'); j('0f82','invalid')
    h('440fb64701 4180f880'); j('0f82','invalid')
    h('4180f8bf'); j('0f87','invalid')
    h('80f9e0'); j('0f85','not_e0')
    h('4180f8a0'); j('0f82','invalid')
    L('not_e0'); h('80f9ed'); j('0f85','not_ed')
    h('4180f89f'); j('0f87','invalid')
    L('not_ed'); h('80f9f0'); j('0f85','not_f0')
    h('4180f890'); j('0f82','invalid')
    L('not_f0'); h('80f9f4'); j('0f85','not_f4')
    h('4180f88f'); j('0f87','invalid')
    L('not_f4'); h('83fa02'); j('0f84','advance')
    h('440fb64702 4180f880'); j('0f82','invalid')
    h('4180f8bf'); j('0f87','invalid')
    h('83fa03'); j('0f84','advance')
    h('440fb64703 4180f880'); j('0f82','invalid')
    h('4180f8bf'); j('0f87','invalid')
    j('e9','advance')
    L('ascii'); h('ba01000000')
    L('advance'); h('4801d7 4829d6 48ffc0 4885f6'); j('0f85','loop')
    L('done'); h('c3')
    L('invalid'); h('48c7c0acffffff c3')  # -EILSEQ (84)
    L('range'); h('48c7c0eaffffff c3')    # -EINVAL (22)
    return a.finish()

def parse_catalog(raw):
    assert digest(raw).hex()==PIN
    magic,target,n,payload,reserved=struct.unpack_from('<8s4I',raw)
    assert (magic,target,reserved)==(b'PZCAT01\0',1,0)
    cursor=24+56*n
    assert cursor+payload==len(raw)
    entries=[]
    for i in range(n):
        id,v,size,align,k,r=struct.unpack_from('<6I',raw,24+56*i)
        b=raw[cursor:cursor+size]; cursor+=size
        assert r==0 and digest(b)==raw[24+56*i+24:24+56*(i+1)]
        entries.append((id,v,b,align,k))
    assert cursor==len(raw)
    return entries

def catalog(entries):
    payload=b''.join(x[2] for x in entries)
    return b'PZCAT01\0'+struct.pack('<4I',1,len(entries),len(payload),0)+b''.join(
        struct.pack('<6I',i,v,len(b),al,k,0)+digest(b) for i,v,b,al,k in entries)+payload

def caller(Image):
    a=Image(); h,L,j=a.h,a.label,a.rel; rel=[]
    def reloc(op,idx):
        h(op); rel.append((0,len(a.b),idx,0,1,0)); h('00000000')
    # BSS scratch: 65537 bytes, detect oversized input without truncation.
    h('48833c2401'); j('0f85','usage')
    h('4883ec10 4531ed'); reloc('4c8d25',4)
    L('read'); h('ba01000100 4c29ea'); j('0f84','large')
    h('4881fa00000100'); j('0f86','read.size')
    h('ba00000100')
    L('read.size'); h('31ff 4b8d342c'); reloc('e8',1)
    h('4885c0'); j('0f88','io'); j('0f84','eof')
    h('4901c5'); j('e9','read')
    L('eof'); h('4c89e7 4c89ee'); reloc('e8',3)
    h('48890424 bf01000000 4889e6 ba08000000'); reloc('e8',2)
    h('4883f808'); j('0f85','io'); h('31ff'); j('e9','exit')
    for name,code in [('usage',1),('large',2),('io',3)]:
        L(name); h('bf'+struct.pack('<I',code).hex()); j('e9','exit')
    L('exit'); h('b83c000000 0f05 0f0b')
    return a.finish(),rel

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,default=HERE.parent)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args()
    root=args.root.resolve(); out=args.out.resolve()
    out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(root/'r24a'))
    from byte_layout import Image
    entries=parse_catalog((root/'r26b/fixtures/services.pzc').read_bytes())
    code=component(Image)
    entries.append((106,1,code,16,0))
    cat=catalog(entries)
    table={i:(v,b,al,k) for i,v,b,al,k in entries}
    app,rel=caller(Image)
    cs=[(0,0,app,len(app),16,0)]
    for i in (100,101,106):
        v,b,al,k=table[i];cs.append((i,v,b,len(b),al,k))
    cs.append((0,0,b'',65537,16,2))
    wire=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rel),0,0,sum(len(b) for i,v,b,m,al,k in cs if i==0),0)+cat+b''.join(
        struct.pack('<6I',i,v,len(b),m,al,k)+digest(b) for i,v,b,m,al,k in cs)+b''.join(
        struct.pack('<6I',*r) for r in rel)+b''.join(b for i,v,b,m,al,k in cs if i==0)
    exe=subprocess.run([root/'r26a/pz-sdk',digest(cat).hex()],input=wire,check=True,capture_output=True).stdout
    subprocess.run([root/'r25g/pz-core','inspect'],input=exe,check=True,capture_output=True)
    for name,data in [('utf8_count.bin',code),('utf8_count.hex',(code.hex()+'\n').encode()),('text.pzc',cat),('textcount.pzs',wire),('textcount',exe)]:
        (out/name).write_bytes(data)
    (out/'textcount').chmod(0o755)
    print('component bytes',len(code),'ELF bytes',len(exe),'catalog SHA256',digest(cat).hex())

if __name__=='__main__':
    main()
