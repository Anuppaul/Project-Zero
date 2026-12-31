"""Independent actual PC/OVMF QEMU oracle for isolated restart lab."""
from pathlib import Path
import sys,struct,contextlib,hashlib,time,os
from layout import image,packages,k
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31k'))
import app_check as a
v=a.v
def run(ram):
    efi,_=image(); v.c.EFI=efi; v.c.IMG=k.disk(efi);v.c.READY=v.READY
    disk=a.volume(a.files(packages()))
    t=time.monotonic()
    with contextlib.closing(v.Guest(ram,False,initial=disk)) as g:
        p,base,sections,bounds,*_=v.ready(g)
        j=g.memory(p+0x38b000,4096)
        assert struct.unpack_from('<8s5Q',j)==(b'PZREC001',2,1,2,1,1),j[:48].hex()
        def q(off):return struct.unpack_from('<Q',j,off)[0]
        assert [q(0x100+i*256) for i in range(3)]==[3,3,4]
        assert q(0x100+2*256+0x30)==6
        assert q(0x400+56)==10 and q(0x400+64+56)==8589934593
        assert struct.unpack_from('<8s7Q',j,0x500)==(b'PZLOAD01',7,3,0,0,3,7,0)
        a.loader(g,p,4,[0,0,1])
        assert a.q(g,p+0x373030)==1 and a.q(g,p+0x373038)==0
        assert a.q(g,p+0x374200)==3 and a.q(g,p+0x374268)==0x325a
        events=v.events(g,p+0x375000+2*0x7000)
        assert any(x[:4]==(6,0,0,3) for x in events),events
        assert sum(x[:4]==(0x80,0,1,3) for x in events)==4,events
        serial=a.read_serial(g);assert b'Apps 1/1\r\n' in serial
        a.check_screen(g,p,4,1)
        assert g.disk.read_bytes()==disk
        g.qmp('cont')
        for i,value in enumerate((42,43),1):
            os.write(g.tx,bytes([value]))
            ack=struct.unpack('<8s3Q',v.c.readn(g.rx,32))
            assert ack[:3]==(b'PZACK002',value,i),ack
        g.qmp('stop');assert g.disk.read_bytes()==disk
        assert g.memory(p+0x38b000,4096)==j
        print(f'PASS {ram} MiB fault, restart, stale generation rejection, exact private scrub, prior SDK results, live UART, unchanged disk; {time.monotonic()-t:.3f}s',flush=True)
def rejected(disk,case):
    v.c.EFI=image()[0];v.c.IMG=k.disk(v.c.EFI);v.c.READY=v.READY
    with contextlib.closing(v.Guest(256,False,initial=disk)) as g:
        marker=g.wait()
        assert marker[:8]==b'PZFAIL02',marker
        p=struct.unpack_from('<Q',marker,24)[0]
        assert a.q(g,p+0x38b028)==0
        assert g.disk.read_bytes()==disk
        print('PASS fail-closed',case,'no successful restart, unchanged disk',flush=True)
if __name__=='__main__':
    print('EFI SHA256',hashlib.sha256(image()[0]).hexdigest(),flush=True)
    run(256);run(384)
    pkgs=packages()
    rejected(a.volume(a.files(pkgs,(0,1))),'missing service')
    pkgs[2]=pkgs[2][:-1]+b'\x01'
    rejected(a.volume(a.files(pkgs)),'altered package')
