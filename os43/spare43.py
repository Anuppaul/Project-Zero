"""Boot an independently stored signed selector with an unreadable primary EFI file."""
from secure43 import *

def test(path):
    mod,ps=packages()
    with Service() as s:
        with tempfile.TemporaryDirectory() as td:
            tmp=Path(td)
            _,k,c=sec.keypair(tmp)
            variables=sec.enrolled(tmp,c)
            signed=[]
            def sign(img):
                (tmp/'out.efi').unlink(missing_ok=True)
                signed.append(sec.sign_pe(img,tmp,k,c))
                return signed[-1]
            raw,img,l=init(path,1,mod,ps,s,sign)
        selector=signed[1]
        backup=boot42.media.make(selector)
        (path/'spare.img').write_bytes(backup)
        (path/'vars.fd').write_bytes(variables)
        drive=path/'release.img'
        media=bytearray(drive.read_bytes())
        assert media.count(selector)==1
        i=media.index(selector)
        media[i:i+len(selector)]=bytes(len(selector))
        expected=bytes(media)
        media[bank_offset(0):bank_offset(0)+abi.BANK]=bytes(abi.BANK)
        drive.write_bytes(media)
        real=subprocess.Popen
        def start(args,**kw):
            if '-machine' in args:
                args=[v.replace('bootindex=2','bootindex=3').replace('bootindex=1','bootindex=2') for v in args]
                args+=['-drive','format=raw,if=none,id=spare,readonly=on,file='+str(path/'spare.img'),
                       '-device','virtio-blk-pci,drive=spare,bootindex=1']
            return real(args,**kw)
        with patch.object(subprocess,'Popen',start),vm(path,1,raw,secure=True) as g:
            x=Build(g,*boot(g,path,0),ps,s)
            assert b'PZ43:SECURE\r\nPZ43:REPAIR\r\nPZ43:RESTORED' in serial(path)
            assert drive.read_bytes()==expected and counters(g,'release')[0]==abi.BANK
            assert not counters(g,'rescue')[0] and not counters(g,'spare')[0]
            x.frame();x.launch(2,1);x.frame();x.stop()
        assert (path/'spare.img').read_bytes()==backup
        assert enroll(str(path/'tpm'))==anchor42(initial(img))
        print('PASS read-only signed rescue ESP, missing main EFI and zeroed active bank, exact OS restored and live, no ESP writes')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as td,profile():test(Path(td))
