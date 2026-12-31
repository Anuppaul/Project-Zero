"""Enrolled Q35 Secure Boot with separately signed native application."""
from pathlib import Path
from unittest.mock import patch
import importlib.util,sys,tempfile,subprocess,json,hashlib
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r33b_integration',Path(__file__).with_name('vm_check.py'))
test=importlib.util.module_from_spec(spec);spec.loader.exec_module(test)
sys.path.insert(0,str(ROOT/'os31o'))
import pci_q35
from secure_vm_check import keypair,sign_pe,enrolled
def run():
    fixture=json.loads(test.FIXTURES.read_text());mod=bytes.fromhex(fixture['modulus'])
    row=fixture['cases'][0];pkg=bytes.fromhex(row['package']);sig=bytes.fromhex(row['signature'])
    old=test.k.discovery.emit
    try:
        test.k.discovery.emit=pci_q35.emit
        raw,labels=test.image(mod)
    finally:test.k.discovery.emit=old
    with tempfile.TemporaryDirectory(prefix='pz-r33b-q35-') as temp:
        tmp=Path(temp);_,key,cert=keypair(tmp)
        variables=tmp/'vars.fd';variables.write_bytes(enrolled(tmp,cert))
        signed=sign_pe(raw,tmp,key,cert)
        print('Q35 raw EFI',len(raw),hashlib.sha256(raw).hexdigest(),flush=True)
        print('Disposable signed EFI SHA256',hashlib.sha256(signed).hexdigest(),flush=True)
        real=subprocess.Popen
        def launch(args,**kw):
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
            test.run(mod,pkg,sig,'valid',raw=(signed,labels))
        print('PASS enrolled Q35 Secure Boot direct resident and independently RSA-signed application; no TPM/release-manager claim',flush=True)
if __name__=='__main__':run()
