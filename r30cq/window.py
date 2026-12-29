"""Direct-byte stdin paragraph CLI, linked by the existing native SDK."""
import sys,struct,tarfile,subprocess
from pathlib import Path
from build import H,R,Image,imm,sha,SIZE,entries
def cli():
    ids=[100,101,188,186];a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(op,i):h(op);rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h('00000000')
    z=lambda l:j('0f84',l);nz=lambda l:j('0f85',l);neg=lambda l:j('0f88',l);go=lambda l:j('e9',l)
    h('48833c2401');nz('usage')
    h('4881ec00060000 4989e7 4531f6')
    L('read');h('ba02040000 4429f2 31ff 4b8d3437');ext('e8',100);h('4885c0');neg('io');z('eof')
    h('4101c6 4181fe01040000');j('0f87','invalid');go('read')
    L('eof');h('4585f6');z('invalid');h('498d7f01 418d76ff');ext('488d15',186);h('b9'+imm(SIZE)+' 450fb607 4531c9');ext('e8',188);h('4885c0');neg('invalid')
    h('41888700050000 bf01000000 498db700050000 ba01000000');ext('e8',101);h('4883f801');nz('io')
    h('31ff');go('exit');L('usage');h('bf01000000');go('exit');L('invalid');h('bf02000000');go('exit');L('io');h('bf03000000')
    L('exit');h('b83c000000 0f05 0f0b')
    return a.finish(),rs,ids
def link(out):
    body,rs,ids=cli();cat=(out/'bidi-paragraph.pzc').read_bytes()
    tab=entries((R/'r30cp/fixtures/fallback-layout.pzc').read_bytes())+[(i,1,(out/f'{i}.bin').read_bytes(),16,int(i==186)) for i in (186,187,188)]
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
    path=out/'bidi-paragraph';path.write_bytes(elf);path.chmod(0o755)
    print('linked',len(elf),sha(elf).hex(),'reproducible request',sha(wire).hex())
if __name__=='__main__':link(Path(sys.argv[1]))
