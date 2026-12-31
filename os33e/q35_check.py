"""Enrolled Q35/SMM direct resident, two independently signed applications."""
from pathlib import Path
from unittest.mock import patch
import contextlib,importlib.util,sys,tempfile,subprocess,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33e_integration',Path(__file__).with_name('vm_check.py'))
test=importlib.util.module_from_spec(spec);spec.loader.exec_module(test)
sys.path.insert(0,str(ROOT/'os31o'))
import pci_q35
from secure_vm_check import keypair,sign_pe,enrolled
def run():
    mod,ps=test.fixtures()
    disk=test.medium('install',ps)
    old=test.k.discovery.emit
    try:
        test.k.discovery.emit=pci_q35.emit
        raw,labels=test.image(mod,"install")
    finally:test.k.discovery.emit=old
    with tempfile.TemporaryDirectory(prefix='pz-r33e-q35-') as temp:
        tmp=Path(temp);_,key,cert=keypair(tmp)
        variables=tmp/'vars.fd';variables.write_bytes(enrolled(tmp,cert));signed=sign_pe(raw,tmp,key,cert)
        print('Q35 raw EFI',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        print('Disposable signed EFI SHA256',hashlib.sha256(signed).hexdigest(),flush=True)
        state=tmp/'state';state.mkdir()
        assert test.nv(str(state),mod)==test.genesis(mod)
        real=subprocess.Popen
        def launch(args,**kw):
            if not any('accel=tcg' in x for x in args):return real(args,**kw)
            args=list(args);assert 'pc,accel=tcg' in args
            args[args.index('pc,accel=tcg')]='q35,accel=tcg,smm=on'
            args+=['-global','driver=cfi.pflash01,property=secure,value=on']
            for i,x in enumerate(list(args)):
                if x.startswith('format=raw,if=ide,index=0,'):
                    args[i]=x.replace('if=ide,index=0','if=none,id=esp')
                    args+=['-device','virtio-blk-pci,drive=esp,bootindex=1']
                elif x.startswith('format=raw,if=ide,index=2,'):
                    args[i]=x.replace('if=ide,index=2','if=none,id=work')
                    args+=['-device','piix3-ide,id=legacy,addr=06','-device','ide-hd,bus=legacy.1,unit=0,drive=work']
            return real(args,**kw)
        with patch.object(test.v.c,'CODE',test.v.c.CODE.with_name('OVMF_CODE_4M.secboot.fd')),patch.object(test.v.c,'VARS',variables),patch.object(subprocess,'Popen',launch):
            with patch.object(test,'image',return_value=(signed,labels)):
                installed=test.run(mod,ps,disk,'install',{2:'alpha001',3:'beta0001'},str(state))
        gen,cat=test.snapshot(installed)
        assert gen==4 and test.nv(str(state))==test.sha(cat[16:48]+test.sha(cat))
        print('PASS enrolled Q35/SMM direct resident with concurrent independently signed apps, native TPM-TIS application catalog NV verified',flush=True)
if __name__=='__main__':run()
