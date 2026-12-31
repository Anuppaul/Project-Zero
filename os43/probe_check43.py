"""Read the running EFI report, compare against QEMU and check the screen."""
import probe43
from lab43 import *
from probe43 import FIELDS
def run(kind):
    data,l=probe43.image()
    assert data==(HERE/'QUALIFY.EFI').read_bytes()
    addr=0x400000+l['release_state']
    real=subprocess.Popen
    def start(args,**kw):
        if '-machine' in args:
            args=args[:]
            if kind=='pc':
                args[args.index('q35,accel=tcg')]='pc,accel=tcg'
                args+=['-device','vmware-svga,romfile=','-netdev','user,id=test','-device','ne2k_pci,netdev=test,romfile=',
                    '-device','piix3-usb-uhci','-drive','if=none,id=testnv,format=raw,file=nv.img','-device','nvme,drive=testnv,serial=PZ43']
                (kw['cwd']/'nv.img').write_bytes(bytes(8<<20))
            else:args+=['-device','VGA,romfile=']
            args[args.index('-serial')+1]='file:serial.log'
            args[args.index('-cpu')+1]+=',+aes,+rdrand'
        return real(args,**kw)
    with patch.object(subprocess,'Popen',start),patch.object(v.c,'IMG',boot42.media.make(data)),contextlib.closing(v.c.Guest(256,False)) as g:
        end=time.monotonic()+75
        while True:
            report=g.memory(addr,112)
            if report[:8]==b'PZQUAL43' and report[108]==1:break
            if time.monotonic()>end:
                raise AssertionError((report,g.regs(),(g.base/'serial.log').read_bytes()[-320:]))
            time.sleep(.2)
        seen={name:struct.unpack_from('<I',report,off)[0] for name,off in FIELDS}
        print('OBSERVED',kind,seen,flush=True)
        text=g.memory(addr+1024,1400).decode('utf-16-le').split('\0')[0]
        assert all(name+' %08X'%seen[name] in text for name,_ in FIELDS)
        devices=g.qmp('query-pci')[0]['devices']
        print('QEMU',[(hex(q['id']['vendor']),hex(q['id']['device']),hex(q['class_info']['class'])) for q in devices],flush=True)
        fn=g.base/'report.ppm'
        g.qmp('screendump',filename=str(fn))
        with Image.open(fn) as im:
            if '--artifacts' in sys.argv:im.save(HERE/(kind+'.png'))
            print('SCREEN',kind,*im.size,t.sha(im.convert('RGB').tobytes()))
            assert im.size==(seen['WIDTH'],seen['HEIGHT'])
        assert seen['HV']==1 and seen['SWEEPS']==32 and seen['RAMERR']==seen['IOERR']==0
        assert seen['PCI']==seen['READ']==len(devices)
        for k,codes in dict(IDE=[0x101],AHCI=[0x106],NVME=[0x108],NET=[2],USB=[0xc03],AUDIO=[0x401,0x403],DISPLAY=[3]).items():
            assert seen[k]==sum(int((q['class_info']['class']>>(8 if codes[0]<256 else 0)) in codes) for q in devices),k
        assert seen['PIIX']==seen['NE2K']==seen['SVGA']==int(kind=='pc')
        print('PASS',kind,'UEFI inventory and 32 scratch sweeps')
if __name__=='__main__':
    for kind in ('pc','q35'):run(kind)
