"""Independent media, unavailable archive and repair interruption tests."""
from lab43 import *
from secure43 import denied

def errors(path):
    mod,ps=packages()
    with Service() as s:
        raw,img,l=init(path,1,mod,ps,s)
        first=initial(img)
        anchor=anchor42(first)
        state=str(path/'tpm')
        release,archive=(path/f for f in ('release.img','rescue.img'))
        original,copy=release.read_bytes(),archive.read_bytes()
        def change(data,at):
            d=bytearray(data);d[at]^=1
            return bytes(d)
        damage=change(original,bank_offset(0)+2048)
        release.write_bytes(damage)
        for name,test in [('mismatched pair',change(copy,51200016)),('changed archive tail',change(copy,bank_offset(0)+abi.BANK-1))]:
            archive.write_bytes(test)
            with vm(path,1,raw) as g:
                denied(g,path)
                assert b'PZ43:REPAIR' not in serial(path)
                assert release.read_bytes()==damage and archive.read_bytes()==test
            assert enroll(state)==anchor
            print('PASS refused',name,'no writes or launch',flush=True)
        archive.write_bytes(copy)
        twin=path/'twin.img'
        twin.write_bytes(copy)
        with vm(path,1,raw,extra=('-drive','file='+str(twin)+',format=raw,if=ide,index=3,id=duplicate')) as g:
            denied(g,path)
            assert b'PZ43:REPAIR' not in serial(path) and not counters(g,'duplicate')[0]
        print('PASS refused duplicate mirror',flush=True)
        rule=path/'fail.conf'
        def error(drive,sector):
            rule.write_text('[inject-error]\nevent = "write_aio"\nsector = "%d"\nerrno = "5"\nimmediately = "on"\n'%sector)
            real=subprocess.Popen
            def start(args,**kw):
                if '-machine' in args:
                    args=args[:]
                    i=next(i for i,a in enumerate(args) if 'id='+drive+',' in a)
                    mode='' if 'werror=' in args[i] else 'werror=report,rerror=report,'
                    args[i]=args[i].replace('file=',mode+'file=blkdebug:'+str(rule)+':')
                return real(args,**kw)
            return patch.object(subprocess,'Popen',start)
        with error('release',abi.LBA+256),vm(path,1,raw) as g:
            end=time.monotonic()+90
            while b'PZREL:FAIL' not in serial(path):
                assert time.monotonic()<end and not g.log.read_bytes(),serial(path)[-230:]
                time.sleep(.05)
            assert b'PZ43:REPAIR' in serial(path) and b'PZ43:RESTORED' not in serial(path)
            assert counters(g,'release')[3] and not counters(g,'rescue')[0]
            print('PASS interrupted UEFI repair',counters(g,'release'),flush=True)
        assert archive.read_bytes()==copy and enroll(state)==anchor
        # A reported short repair may already have corrected the early bytes.
        # Reproduce an incomplete bank at the last sector for the cold retry.
        d=bytearray(release.read_bytes())
        d[bank_offset(0)+abi.BANK-512:bank_offset(0)+abi.BANK]=b'\xff'*512
        release.write_bytes(d)
        with error('rescue',abi.LBA+abi.STEP+17),vm(path,1,raw) as g:
            x=Build(g,*boot(g,path,0),ps,s)
            assert b'PZ43:RESTORED' in serial(path) and release.read_bytes()==original
            x.frame()
            slot=x.preview42(first,l,0x5600)
            before=counters(g,'release')
            x.refused();x.stop()
            assert counters(g,'release')==before and x.u(abi.B+16)==9
            assert counters(g,'rescue')==(17*512,17,0,1),counters(g,'rescue')
            pos=bank_offset(1)
            assert archive.read_bytes()==copy[:pos]+slot[:17*512]+copy[pos+17*512:]
            print('PASS cold exact repair, sector 18 archive EIO, no primary install')
        assert enroll(state)==anchor and release.read_bytes()==original
        print('PASS TPM unchanged for all rejected updates')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():errors(Path(td))
