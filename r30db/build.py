"""R30-D-B. Literal SysV x86-64 bytes, relative fixups and catalog packing."""
from pathlib import Path
import sys,struct,subprocess,tarfile,hashlib
H=Path(__file__).resolve().parent
R=H.parent
sys.path[:0]=[str(R/'r24a')]
from byte_layout import Image,imm
from importlib.util import spec_from_file_location,module_from_spec
spec=spec_from_file_location('prior',R/'r30da/build.py')
prior=module_from_spec(spec)
spec.loader.exec_module(prior)
sha=prior.sha

def select():
    # n, current, width, operation, x. All unsigned 32-bit.
    a=Image();h,j,L=a.h,a.rel,a.label
    for check,cond in [('8d47ff 3dff000000','87'),('39fe','83'),('39fa','82'),('81fa00040000','87')]:
        h(check);j('0f'+cond,'bad')
    h('83f901');j('0f84','pointer')
    h('4585c0');j('0f85','bad')
    h('89f0 85c9');j('0f84','done')
    for op,label in enumerate(['left','right','first','last'],2):
        h('83f9%02x'%op);j('0f84',label)
    L('bad');h('48c7c0eaffffff c3')
    L('pointer');h('4139d0');j('0f83','bad')
    h('89d1 4489c0 0fafc7 31d2 f7f1 c3')
    L('left');h('85c0');j('0f84','done');h('ffc8 c3')
    L('right');h('ffc0 39f8');j('0f82','done')
    L('last');h('8d47ff c3')
    L('first');h('31c0')
    L('done');h('c3')
    return a.finish()

def graph(line):
    # pixels, pixel_count, descriptor, descriptor_words. Snapshot before paint.
    a=Image();h,j,L=a.h,a.rel,a.label
    for check,cond in [('4885ff','84'),('4885d2','84'),('4883f909','82'),('4881f908010000','87'),
                       ('488d048a 4839d0','82'),('4881fe00001000','87'),('488d04b7 4839f8','82')]:
        h(check);j('0f'+cond,'early')
    h('53 4154 4155 4156 4157 4881ec50040000 4989fc 4989f5 488d5c2430 4889df 4889d6 4189ce f3a5')
    # rbx=descriptor, r12=surface, r13=count, r14=index, r15=next x
    for check,cond in [('4183ee08 44397308','85'),('443933','82'),('813b00040000','87'),
                       ('8b4304 ffc8 3dff030000','87'),('ffc0 0faf03 4c39e8','85'),
                       ('837b0c00','84'),('837b1001','87'),('44397314','83'),
                       ('8b4318 0b431c 3dffffff00','87')]:
        h(check);j('0f'+cond,'bad')
    L('validate');h('428b44b31c 3b430c');j('0f87','bad');h('41ffce');j('0f85','validate')
    h('488b03 48890424 4531ff')
    L('sample')
    # x range [ceil(i*W/n), ceil((i+1)*W/n)). y from exact unsigned 64-bit product.
    h('44897c2420 418d4601 0faf03 034308 ffc8 31d2 f77308 4189c7')
    h('8b4b04 ffc9 428b44b320 f7e1 f7730c 29c1 894c2424')
    h('8b4318 44397314');j('0f85','color');h('8b431c')
    L('color');h('89442418 837b1000');j('0f85','line')
    h('8b542420 0faf0b 01d1 498d3c8c 4489f9 29d1 8b7304 2b742424')
    L('row');h('4989f8 4189c9 f3ab 4489c9 8b13 498d3c90 ffce');j('0f85','row');j('e9','advance')
    L('line');h('488b442420 4889442410 4585f6');j('0f85','segment');h('4889442408')
    L('segment');h('4c89e7 4c89ee 4889e2');j('e8','dda')
    h('488b442410 4889442408')
    L('advance');h('41ffc6 44397308');j('0f87','sample')
    # Selected point remains visible across following segments.
    h('837b1000');j('0f84','success')
    h('8b4314 0faf03 034308 ffc8 31d2 f77308 4189c7 8b4b04 ffc9 8b4314 8b448320 f7e1 f7730c 29c1 0faf0b 4401f9 8b431c 4189048c')
    L('success');h('4c89e8');j('e9','done')
    L('bad');h('48c7c0eaffffff')
    L('done');h('4881c450040000 415f 415e 415d 415c 5b c3')
    L('early');h('48c7c0eaffffff c3')
    L('dda');a.b.extend(line)
    return a.finish()

def table():
    t=prior.entries((R/'r30cy/fixtures/arabic-shape.pzc').read_bytes())
    t.extend((i,1,(R/f'r30da/fixtures/{i}.bin').read_bytes(),16,0) for i in (209,210))
    assert prior.catalog(t)==(R/'r30da/fixtures/widget-state.pzc').read_bytes()
    assert sha(prior.catalog(t)).hex()=='dbe5e287c558caf5baba06653d99a8133a3374100459bc1079b5f0a79de326bd'
    line=next(b for i,v,b,al,k in t if i==119)
    return t+[(211,1,select(),16,0),(212,1,graph(line),16,0)]

def cli():
    ids=[100,101,211,212];a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(i):
        h('e8');rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h('00000000')
    h('48833c2401');j('0f85','fail')
    h('4881ec00100100 4531e4')
    L('read');h('31ff 4a8d3424 ba0d000000 4429e2');ext(100)
    h('4885c0');j('0f88','fail');j('0f84','ready')
    h('4101c4 4183fc0c');j('0f86','read');j('e9','fail')
    L('ready');h('4183fc0c');j('0f85','fail')
    h('bf08000000 be03000000 ba80000000 8b4c2404 448b442408');ext(211)
    h('4885c0');j('0f88','fail')
    j('488d35','descriptor');h('488d7c2410 b908000000 f348a5 89442424 8b0424 89442420')
    h('4c8da42400010000 4c89e7 b8edf6ff00 b900200000 f3ab')
    h('4c89e7 be00200000 488d542410 b910000000');ext(212)
    h('483d00200000');j('0f85','fail')
    h('bf01000000 4c89e6 ba00800000');ext(101)
    h('483d00800000');j('0f85','fail')
    h('31ff');j('e9','exit')
    L('fail');h('bf01000000')
    L('exit');h('b83c000000 0f05 0f0b')
    L('descriptor');a.b.extend(struct.pack('<16I',128,64,8,100,0,3,0x206f75,0xbd512a,12,42,28,75,61,100,25,55))
    return a.finish(),rs,ids

def link(out,tab,cat,program,name):
    body,rs,ids=program()
    allentries={i:(v,b,al,k) for i,v,b,al,k in tab};cs=[(0,0,body,len(body),16,0)]
    for i in ids:
        v,b,al,k=allentries[i];cs.append((i,v,b,len(b),al,k))
    wire=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(cs),len(rs),0,0,len(body),0)+cat+b''.join(struct.pack('<6I',i,v,len(b),m,al,k)+sha(b) for i,v,b,m,al,k in cs)+b''.join(struct.pack('<6I',*r) for r in rs)+body
    with tarfile.open(R/'r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz','r:gz') as f:
        core=out.parent/'.tool-pz-core';n=next(n for n in f.getnames() if n.endswith('/bin/pz-core') or n=='bin/pz-core');core.write_bytes(f.extractfile(n).read());core.chmod(0o700)
    sdk=out.parent/'.tool-pz-sdk';sdk.write_bytes((R/'r30ci/fixtures/pz-sdk-expanded').read_bytes());sdk.chmod(0o700)
    try:
        p=subprocess.run([sdk,sha(cat).hex()],input=wire,capture_output=True);assert p.returncode==0,(p.returncode,p.stderr)
        elf=p.stdout;subprocess.run([core,'inspect'],input=elf,check=True,capture_output=True)
    finally:sdk.unlink();core.unlink()
    path=out/name;path.write_bytes(elf);path.chmod(0o755)
    print('linked',len(elf),sha(elf).hex(),'reproducible request',sha(wire).hex())

if __name__=='__main__':
    out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
    tab=table();cat=prior.catalog(tab)
    for i,v,b,al,k in tab[-2:]:
        (out/f'{i}.bin').write_bytes(b)
        (out/f'{i}.hex').write_text(b.hex()+'\n')
    (out/'charts.pzc').write_bytes(cat)
    import window
    link(out,tab,cat,cli,"chart-demo")
    link(out,tab,cat,window.code,"chart-window")
