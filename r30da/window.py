"""Native SDK linked interactive-event-to-frame consumer (offscreen)."""
import struct,tarfile,subprocess,sys
from pathlib import Path
from build import H,R,Image,imm,sha,entries
W,HGT=320,200;N=W*HGT
SCENE=[(7,0,12,12,296,176,0,0),(1,0,28,27,112,33,0,0),(1,1,151,27,141,33,0,0),
       (2,0,28,73,28,28,0,0),(3,0,75,73,28,28,1,9),(3,0,118,73,28,28,0,9),
       (4,0,166,73,56,28,0,0),(5,0,28,117,264,22,25,100),(6,0,28,154,264,18,72,100)]
def cli():
    ids=[100,101,209,210];a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(i):h('e8');rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h('00000000')
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    h('48833c2401');nz('fail');h('4881ec00000400 4989e7 4531f6')
    L('read');h('ba01030000 4429f2 31ff 4b8d3437');ext(100);h('4885c0');neg('fail');z('eof');h('4101c6 4181fe00030000');j('0f87','fail');go('read')
    L('eof');h('4489f0 31d2 b90c000000 f7f1 85d2');nz('fail')
    j('488d35','scene');h('498dbf00040000 b9'+imm(len(SCENE)*4)+' f348a5 4531ed')
    L('events');h('4539f5');z('paint');h('498dbf00040000 be'+imm(len(SCENE))+' 4b8d142f 4889f9 41b8'+imm(len(SCENE)));ext(209);h('4885c0');neg('fail');h('4183c50c');go('events')
    L('paint');h('4d8da700100000 4c89e7 b8f1e8e000 b9'+imm(N)+' f3ab')
    h('4c89e7 be'+imm(N)+' 498d9700040000 b9'+imm(len(SCENE))+' 41b8'+imm(W)+' 41b9'+imm(HGT));ext(210);h('4885c0');neg('fail')
    for off in range(0,N*4,65536):
        n=min(65536,N*4-off);h('bf01000000 498db424'+imm(off)+' ba'+imm(n));ext(101);h('483d'+imm(n));nz('fail')
    h('31ff');go('exit');L('fail');h('bf01000000');L('exit');h('b83c000000 0f05 0f0b')
    L('scene');a.b.extend(b''.join(struct.pack('<8I',*r) for r in SCENE));return a.finish(),rs,ids
def link(out):
    body,rs,ids=cli();cat=(out/'widget-state.pzc').read_bytes()
    tab=entries((R/'r30cy/fixtures/arabic-shape.pzc').read_bytes())+[(i,1,(out/f'{i}.bin').read_bytes(),16,0) for i in (209,210)]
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
    path=out/'widget-demo';path.write_bytes(elf);path.chmod(0o755)
    print('linked',len(elf),sha(elf).hex(),'reproducible request',sha(wire).hex())
if __name__=='__main__':link(Path(sys.argv[1]))
