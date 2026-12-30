"""Actual OVMF custom-key Secure Boot lab, external signing/VM tooling only.
Keys generated in an isolated temporary directory; no production keys or
firmware variables altered. All guest logic comes from literal bytes.
"""
import os,sys,tempfile,subprocess,struct,time,json,select,datetime,uuid,hashlib
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes,serialization
from cryptography import x509
from cryptography.x509.oid import NameOID
from tpm_probe import ROOT
from secure_chain import *
sys.path.insert(0,str(ROOT/'os31n'))
from sign_vm_check import memory_file,SerialReader,qmp_command
from release_media import make
from crypto_check import build
import ctypes as C
TOOLS=ROOT/'vm-lab/root/usr/bin'
def keypair(tmp):
    key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Project Zero disposable Secure Boot lab')])
    now=datetime.datetime.now(datetime.timezone.utc)
    cert=x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(x509.random_serial_number()).not_valid_before(now-datetime.timedelta(days=1)).not_valid_after(now+datetime.timedelta(days=365)).sign(key,hashes.SHA256())
    k=tmp/'key.pem';c=tmp/'cert.pem'
    fd=os.open(k,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'wb') as f:f.write(key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
    c.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return key,k,c
def sign_pe(b,tmp,k,c):
    src=tmp/'in.efi';dst=tmp/'out.efi';src.write_bytes(b)
    subprocess.run([str(TOOLS/'sbsign'),'--key',str(k),'--cert',str(c),'--output',str(dst),str(src)],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return dst.read_bytes()
def enrolled(tmp,c):
    path=tmp/'enrolled.fd';g=str(uuid.UUID('505a4f53-0031-4001-8000-000000000011'))
    env=os.environ.copy();env['PYTHONPATH']=str(ROOT/'vm-lab/root/usr/lib/python3/dist-packages')
    subprocess.run([sys.executable,str(TOOLS/'virt-fw-vars'),'-i',os.environ['OVMF_VARS'],'--set-pk',g,str(c),'--add-kek',g,str(c),'--add-db',g,str(c),'--sb','-o',str(path)],env=env,check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    return path.read_bytes()
def run_vm(efi,variables,terminal,timeout=17):
    with tempfile.TemporaryDirectory(prefix='pz-secure-vm-') as tmp:
        path=tmp+'/serial'
        for suffix in ('.in','.out'):os.mkfifo(path+suffix,0o600)
        tx=os.open(path+'.in',os.O_RDWR|os.O_NONBLOCK);rx=os.open(path+'.out',os.O_RDWR|os.O_NONBLOCK)
        disk=memory_file('pz-secure-esp',make(efi));vars=memory_file('pz-secure-vars',variables)
        args=[os.environ['QEMU'],'-L',os.environ['QEMU_DATA'],'-machine','q35,accel=tcg,smm=on','-cpu','qemu64,+nx','-m','256','-nodefaults','-display','none','-monitor','none','-qmp','stdio','-serial','pipe:'+path,'-no-reboot','-nic','none',
              '-global','driver=cfi.pflash01,property=secure,value=on',
              '-drive',f'if=pflash,unit=0,format=raw,readonly=on,file={Path(os.environ["OVMF_CODE"]).with_name("OVMF_CODE_4M.secboot.fd")}',
              '-drive',f'if=pflash,unit=1,format=raw,file=/proc/self/fd/{vars}',
              '-drive',f'if=none,format=raw,id=esp,readonly=on,file=/proc/self/fd/{disk}','-device','virtio-blk-pci,drive=esp,bootindex=1']
        p=None;out=bytearray()
        try:
            p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0,pass_fds=(disk,vars))
            assert 'QMP' in json.loads(p.stdout.readline());qmp_command(p,'qmp_capabilities')
            end=time.monotonic()+timeout
            while time.monotonic()<end:
                if select.select([rx],[],[],.1)[0]:out.extend(os.read(rx,65536))
                if terminal is not None and terminal in out:break
                if p.poll() is not None:raise RuntimeError(p.stderr.read().decode())
            if terminal is not None:assert terminal in out,bytes(out[-2000:])
            qmp_command(p,'quit');p.wait(timeout=10)
            return bytes(out)
        finally:
            if p and p.poll() is None:p.kill();p.wait()
            for fd in (tx,rx,disk,vars):os.close(fd)
def main():
    with tempfile.TemporaryDirectory(prefix='pz-signing-') as d:
        tmp=Path(d);key,k,c=keypair(tmp);variables=enrolled(tmp,c)
        nb=key.public_key().public_numbers().n.to_bytes(256,'little')
        raw=child();signed=sign_pe(raw,tmp,k,c)
        mapping,f=build()
        def signature(payload):
            exp=C.create_string_buffer(key.private_numbers().d.to_bytes(256,'little'),256);out=C.create_string_buffer(256)
            try:assert f['n_sign'](payload,len(payload),exp,nb,out)==0;key.public_key().verify(out.raw[::-1],payload,padding.PKCS1v15(),hashes.SHA256());return out.raw
            finally:C.memset(exp,0,256)
        valid=loader(signed,nb,signature(signed))
        outer=sign_pe(valid,tmp,k,c)
        out=run_vm(outer,variables,DONE)
        assert all(x in out for x in (BEGIN,GATE,VERIFIED,CHILD,DONE)) and FAIL not in out
        print('PASS custom-key Secure Boot: firmware-authenticated native loader, native RSA child verification, firmware-authenticated child execution',flush=True)
        bad=bytearray(signature(signed));bad[0]^=1
        out=run_vm(sign_pe(loader(signed,nb,bytes(bad)),tmp,k,c),variables,FAIL)
        assert GATE in out and VERIFIED not in out and CHILD not in out
        print('PASS signed loader rejects invalid child RSA signature',flush=True)
        out=run_vm(sign_pe(loader(raw,nb,signature(raw)),tmp,k,c),variables,FAIL)
        assert VERIFIED in out and CHILD not in out
        print('PASS firmware refuses unsigned child even after native signature accepted',flush=True)
        out=run_vm(outer,Path(os.environ['OVMF_VARS']).read_bytes(),FAIL)
        assert BEGIN in out and GATE not in out and CHILD not in out
        print('PASS native loader refuses setup mode / disabled Secure Boot',flush=True)
        out=run_vm(valid,variables,None,12)
        assert BEGIN not in out and CHILD not in out
        print('PASS unsigned outer loader not executed under custom-key Secure Boot',flush=True)
        print('PASS bounded authenticated boot chain; not TPM-backed release lifecycle',flush=True)
if __name__=='__main__':main()
