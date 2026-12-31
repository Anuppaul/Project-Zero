"""Whole-device and boot oracle across three generations and cold damage recovery."""
from lab43 import *

def compare_disk(file,old,slot,gen):
    observed=file.read_bytes()
    pos=bank_offset(gen)
    assert observed==old[:pos]+slot+old[pos+abi.BANK:]
    return observed

def run(path,n):
    mod,ps=packages()
    with Service() as srv:
        raw,img,l=init(path,n,mod,ps,srv)
        state=str(path/'tpm')
        media=[path/name for name in ('release.img','rescue.img')]
        original=[file.read_bytes() for file in media]
        slot=initial(img)
        with vm(path,n,raw) as g,patch.object(m,'stats',lambda g:counters(g,'work')):
            for gen in range(3):
                p,bounds=boot(g,path,gen)
                if gen:
                    elapsed=time.monotonic()-stamp
                    print('INSTALL',gen,'ms',round(elapsed*1000,3),'both copies',t.sha(slot),flush=True)
                for k,drive in enumerate(('release','rescue')):
                    assert counters(g,drive)==(gen*abi.BANK,gen*3072,gen+(gen+1 if drive=="release" else 0),0),counters(g,drive)
                    original[k]=compare_disk(media[k],original[k],slot,gen)
                x=Build(g,p,bounds,ps,srv)
                x.setup(raw);private(x)
                print('SCREEN',gen,x.frame())
                if gen:
                    x.shortcut(1 if gen==1 else 0)
                    x.frame();x.menu()
                if gen==2:x.stop();break
                if not gen:x.key('down')
                slot=x.preview42(slot,l,0x5601 if not gen else 0x5600)
                assert [file.read_bytes() for file in media]==original
                stamp=time.monotonic();x.publish()
            assert serial(path).count(b'PZREL:SUCCESS')==3 and b'PZ43:' not in serial(path)
        assert enroll(state)==anchor42(slot)
        # Destroy both primary records. Only the newest committed bank may
        # return. Leave the older damaged bank as a byte-level scope witness.
        damage=bytearray(original[0])
        for i in (0,1):damage[bank_offset(i)+2048]^=1
        media[0].write_bytes(damage)
        stamp=time.monotonic()
        with vm(path,n,raw) as g:
            x=Build(g,*boot(g,path,0,2),ps,srv)
            assert b'PZ43:REPAIR\r\nPZ43:RESTORED\r\nPZREL:SUCCESS' in serial(path)
            assert counters(g,'release')[0]==abi.BANK and not counters(g,'rescue')[0]
            print('RESTORE ms',round((time.monotonic()-stamp)*1000,3),'UEFI writes',counters(g,'release'))
            original[0]=compare_disk(media[0],damage,slot,2)
            assert media[1].read_bytes()==original[1]
            x.frame();x.shortcut(0);x.frame();x.stop()
        assert enroll(state)==anchor42(slot)
        with vm(path,n,raw,mirror=False) as g:
            x=Build(g,*boot(g,path,0,2),ps,srv)
            assert b'PZ43:DEGRADED' in serial(path)
            x.frame()
            x.preview42(slot,l,0x5600)
            x.refused()
            assert not counters(g,'release')[0] and x.u(abi.B+16)==9
            x.frame();x.stop()
            print('PASS missing mirror, desktop available, F6 refused before primary writes')
        assert enroll(state)==anchor42(slot) and m.nv(state)==Oracle(raw).digest()
        assert [file.read_bytes() for file in media]==original
        print('PASS R43',n,'vCPUs, A/B/A, two device comparison, cold exact repair, degraded read and both anchors')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():run(Path(td),int(sys.argv[1]))
