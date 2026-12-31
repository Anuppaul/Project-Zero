"""Run unchanged R35 and R34 application workloads under the new resident."""
from lab36 import *
from records import DATA,PT,FROZEN,RO,CODE,MAPPED
sys.path.insert(0,str(z.HERE.parent/'os35'))
import check_ui as old
def service_maps(g,p,fault):
    efi=v.c.EFI
    with patch.object(b,'SIZE',END):_,_,_,sections=b.pe()
    base=p-sections['.data'][1]
    code=base+sections['.text'][1]+efi.index(z.controls.body(f.k.Bytes))-sections['.text'][3]
    ro=base+sections['.rdata'][1]+efi.index(RO)-sections['.rdata'][3]
    assert g.memory(code+4096,len(CODE))==CODE and g.memory(ro,len(RO))==RO
    root=p+0x375000
    nx=1<<63
    for k in (0,1):
        addr=root+0x7000*k
        # Exact user tree. Supervisor root at index zero is shared, U/S clear.
        expected={0:b.q(g,p,0x123000)&~32,8:addr+4096+7,4096:addr+8192+7,8192:addr+12288+7,
                  12288:addr+24576+5,12296:addr+16384+nx+7,12312:addr+20480+nx+7}
        if not k:
            expected[12320]=p+0x41a000+nx+5
            for n in range(300):expected[12416+8*n]=p+0x1b0000+4096*n+nx+7
            for i in range(3):expected[0x2008+8*i]=p+PT+i*4096+7
            for i in range(4):expected[0x3028+8*i]=p+FROZEN+i*4096+nx+5
            pages={}
            for start,base,count,flags in [(0,code,1+len(CODE)//4096,5),(64,ro,len(RO)//4096,nx+5),
                      (512,p+MAPPED,512,nx+7),(1025,p+MAPPED+0x200000,176,nx+7)]:
                for j in range(count):pages[start+j]=base+j*4096+flags
            assert {i:x&~96 for i,x in enumerate(t.qwords(g,p+PT,1536)) if x}==pages
        actual={i*8:e&~(96 if i>=1536 else 32) for i,e in enumerate(t.qwords(g,addr,2048)) if e}
        assert expected==actual,(list(actual.items()-expected.items())[:4],list(expected.items()-actual.items())[:4])
    worker=z.render.worker(f.k.Bytes,fault)
    assert g.memory(root+0x6100,len(worker))==worker
    assert g.memory(p+STATE+120,8)==b'PZSCN035'
if __name__=='__main__':
    with profile():
        if sys.argv[1]=='legacy':
            with patch.multiple(old,z=z,profile=profile,service_maps=service_maps,END=END):
                old.run(4,True)
        elif sys.argv[1]=='secure':
            import q35
            q35.run()
        else:t.suite(int(sys.argv[1]),'--short' in sys.argv)
