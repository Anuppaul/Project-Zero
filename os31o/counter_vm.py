"""Q35 Secure Boot VM policy transactions with a test-only COM2 device.
The host passes exact guest wire commands to a disposable libtpms engine.
No production enrollment. The separate TCG2 image is tested for absence.
"""
import select
import counter_io
import tpm_model_check as engine
from tpm_probe import COMMANDS
from pathlib import Path
import sys,os,struct,hashlib,tempfile,subprocess,contextlib,time,re,ctypes as C
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from tpm_probe import ROOT
from secure_chain import emit_gate
from secure_vm_check import keypair,sign_pe,enrolled
from crypto_check import build
import manager_o,release_n,authority_o as authority,crypto
from build import Bytes,align
from release_media import make
import vm_release as vm
import release_oracle as rel
import resident_q35
def run(study=None):
    with tempfile.TemporaryDirectory(prefix='pz-secure-release-') as d:
        tmp=Path(d);fw,k,c=keypair(tmp);variables=enrolled(tmp,c)
        varfile=tmp/'vars.fd';varfile.write_bytes(variables)
        oldcode,oldvars=vm.v.c.CODE,vm.v.c.VARS
        vm.v.c.CODE=oldcode.with_name('OVMF_CODE_4M.secboot.fd')
        vm.v.c.VARS=varfile
        originals=(vm.K,vm.L)
        raw1,raw2=resident_q35.images()
        for raw in (raw1,raw2):
            print('Unsigned native resident SHA256',hashlib.sha256(raw).hexdigest(),flush=True)
        imgs=tuple(sign_pe(img,tmp,k,c) for img in (raw1,raw2))
        vm.K,vm.L=imgs
        mapping,functions=build()
        keys=[rsa.generate_private_key(public_exponent=65537,key_size=2048) for _ in range(3)]
        mods=[key.public_key().public_numbers().n.to_bytes(256,'little') for key in keys]
        def sign(i,data):
            key=keys[i];exp=C.create_string_buffer(key.private_numbers().d.to_bytes(256,'little'),256);out=C.create_string_buffer(256)
            try:
                assert functions['n_sign'](data,len(data),exp,mods[i],out)==0
                key.public_key().verify(out.raw[::-1],data,padding.PKCS1v15(),hashes.SHA256())
                return out.raw
            finally:C.memset(exp,0,256)
        sigs=[sign(i+1,img) for i,img in enumerate(imgs)]
        fps=b''.join(hashlib.sha256(x).digest() for x in mods[1:])
        records=[]
        for e,m,p in [(1,1,1),(2,3,2),(3,2,2)]:
            hdr=struct.pack('<8s7Q',b'PZNKEY01',e,m,p,1,2,0,0)+fps
            records.append(hdr+sign(0,hdr)+bytes(128))
        def artifact(mode,transport='test-com2'):
            a=Bytes();manager_o.emit(a,mode)
            release_n.emit(a,tuple(map(len,imgs)))
            release_n.emit_signatures(a,tuple(map(len,imgs)),mods[1:],sigs)
            authority.emit(a,mods[0],records,fps)
            if callable(transport):transport(a)
            else:counter_io.emit(a,transport=transport)
            emit_gate(a);crypto.emit(a)
            ro=align(0x1000+len(a.raw),4096)
            a.labels['rel_v1']=ro;a.labels['rel_v2']=ro+0x200000
            efi=manager_o.pack(a,b''.join(img.ljust(0x200000,b'\0') for img in imgs),state_bytes=0x224000)
            return sign_pe(efi,tmp,k,c)
        real=subprocess.Popen
        fds=[]
        wire=study is None
        topology="unique"
        def launch(args,**kw):
            args=list(args)
            # OVMF SMM Secure Boot requires q35. Use firmware-visible virtio
            # BlockIO for release operations rather than the old PIIX IDE bus.
            for machine in ('q35,accel=tcg','pc,accel=tcg'):
                if machine in args:
                    args[args.index(machine)]='q35,accel=tcg,smm=on'
                    args+=['-global','driver=cfi.pflash01,property=secure,value=on']
            for i,x in enumerate(list(args)):
                if x.startswith('ide-hd,bus=ide.0,unit='):
                    drive=x.split('drive=',1)[1]
                    args[i]='virtio-blk-pci,drive='+drive
                if x.startswith('format=raw,if=ide,index=2'):
                    args[i]=x.replace('if=ide,index=2','if=none,id=work')
                    if topology!='absent':
                        args+=['-device','piix3-ide,id=legacy,addr=06','-device','ide-hd,bus=legacy.1,unit=0,drive=work']
                    if topology=='ambiguous':
                        args+=['-device','piix3-ide,id=otherlegacy,addr=07']
                if x=='format=raw,if=ide,index=0,cache=writeback,file=target.img':
                    args[i]='format=raw,if=none,id=rel,cache=writeback,file=target.img'
                    args+=['-device','virtio-blk-pci,drive=rel,bootindex=1']
            if wire:
                fds.extend(vm.v.c.channel(str(kw['cwd']/'counter')))
                args+=['-serial','pipe:counter']
            return real(args,**kw)
        def policy(disk,e):
            at=(100003+(e-1)%2)*512
            return disk[:at]+records[e-1]+disk[at+512:]

        # The vTPM profile shares the same signed inputs and Q35 wiring.
        # It builds no COM2 media and never uses the host device relay.
        if study is not None:
            try:return study(artifact,imgs,policy,launch)
            finally:
                vm.v.c.CODE,vm.v.c.VARS=oldcode,oldvars
                vm.K,vm.L=originals

        media=[bytes(make(artifact(i),deployment=i==0)) for i in range(6)]
        print('Prepared six disposable signed release media; starting actual VM',flush=True)
        no_tpm=bytes(make(artifact(1,'tcg2'),deployment=False))
        def boot(title,disk,mode,expected,version=None,cut=None,tcg=False):
            nonlocal wire
            wire=not tcg
            cmd=no_tpm if tcg else (media[mode] if mode else None)
            events=[]
            framing=bytearray()
            print('START',title,flush=True)
            try:
                with contextlib.closing(vm.Guest(disk,command=cmd)) as g:
                    deadline=time.monotonic()+45
                    while True:
                        if time.monotonic()>deadline or g.proc.poll() is not None:
                            raise TimeoutError((title,g.serial[-256:],events))
                        ready=select.select([g.rx]+fds[1:],[],[],0.1)[0]
                        if g.rx in ready:
                            g.serial.extend(os.read(g.rx,65536))
                            if b'PZREL:FAIL\r\n' in g.serial:
                                # A transport error must not satisfy a policy-denial test.
                                if not tcg and not version and not cut:
                                    g.qmp('stop')
                                    addr=g.regs()['R15']
                                    auth=struct.unpack('<7q',g.memory(addr+0x220000,56))
                                    if not events:assert auth[-1]==-74,(events,auth)
                                    else:
                                        assert events==['read'] and auth[-1] in (0,-13),(events,auth)
                                if version or cut:
                                    g.qmp('stop')
                                    p=g.regs()['R15']
                                    print('Failure',events,repr(g.serial[-180:]),'auth',struct.unpack('<7q',g.memory(p+0x220000,56)),'response',g.memory(p+0x221000,32).hex(),flush=True)
                                assert version is None and cut is None and b'PZREL:SUCCESS' not in g.serial
                                assert b'PZREL:TARGET' in g.serial
                                after=g.shutdown()
                                break
                            if b'PZREL:VERSION:' in g.serial and g.serial.endswith(b'\r\n'):
                                assert version and not cut and b'PZREL:SUCCESS\r\n' in g.serial
                                assert f'PZREL:VERSION:{version}\r\n'.encode() in g.serial
                                if mode==0:vm.resident(g,version,full=True)
                                after=g.shutdown()
                                break
                        if wire and fds[1] in ready:
                            read=vm.v.c.readn
                            # OVMF may mirror its console output on COM2.
                            framing.extend(read(fds[1],1))
                            if not framing.endswith(counter_io.FRAME):
                                assert len(framing)<65536
                                continue
                            framing.clear()
                            header=read(fds[1],10)
                            n=struct.unpack_from('>I',header,2)[0]
                            assert 10<n<=64,header.hex()
                            packet=header+read(fds[1],n-10)
                            name=next(k for k in ('read','increment') if packet==COMMANDS[k])
                            events.append(name)
                            if name=='increment':
                                assert events==['read']*3+['increment']
                                assert mode in (4,5) and g.target_disk.read_bytes()==expected
                                if cut=='before':
                                    after=g.shutdown(kill=True)
                                    break
                            answer=engine.send(packet)
                            assert engine.status(answer)==0
                            if name=='increment' and cut=='after':
                                after=g.shutdown(kill=True)
                                break
                            # Pace the fixture below the UART FIFO limit.
                            for offset in range(0,len(answer),8):
                                chunk=answer[offset:offset+8]
                                assert os.write(fds[0],chunk)==len(chunk)
                                time.sleep(.002)
                    assert after==expected,title
                    if tcg:assert not events
                    elif cut:assert events==['read']*3+['increment']
                    elif version and mode in (4,5):assert events==['read']*3+['increment','read']
                    elif version and mode==1:assert events==['read']*3
                    elif version:assert events==['read']
                    else:assert 'increment' not in events
                    print('PASS',title,'wire',events,'full target exact',flush=True)
                    return after
            finally:
                while fds:os.close(fds.pop())

        try:
            with patch.object(subprocess,'Popen',launch):
                blank=media[0]
                boot('TCG2 missing, refused before policy write',blank,1,blank,tcg=True)
                expected=policy(bytes(rel.expected_after(blank,imgs,1)),1)
                a=boot('install A at enrolled epoch 1',blank,1,expected,1)
                b=policy(a,2)
                staged=boot('cut after durable policy before increment',a,4,b,cut='before')
                assert engine.read()==1
                boot('staged epoch 2 cannot authorize B',staged,2,staged)
                boot('staged epoch 2 boots A at counter 1',staged,0,staged,1)
                boot('resume authorized rotation once',staged,4,b,1)
                assert engine.read()==2
                boot('restored epoch 1 snapshot refused',a,0,a)
                c2=boot('install B under epoch 2',b,2,bytes(rel.expected_after(b,imgs,2)),2)
                f=policy(c2,3)
                committed=boot('cut after increment before response',c2,5,f,cut='after')
                assert engine.read()==3
                boot('uncertain revocation cannot increment twice',committed,5,committed)
                boot('restored epoch 2 snapshot refused',c2,0,c2)
                boot('revoked A rollback refused',committed,3,committed)
                bad=bytearray(committed);bad[100003*512+178]^=1
                boot('corrupt signed policy refused',bytes(bad),0,bytes(bad))
                boot('recovered epoch 3 boots B',committed,0,committed,2)
                assert engine.read()==3
                print('PASS COM2 lab only, separate QEMU processes, one persistent libtpms process. No positive TCG2 or physical claim.')
        finally:
            vm.v.c.CODE,vm.v.c.VARS=oldcode,oldvars
            vm.K,vm.L=originals

def main():
    if not __debug__:raise RuntimeError('assertions required')
    cwd=os.getcwd()
    with tempfile.TemporaryDirectory(prefix='pz-counter-engine-') as td:
        os.chdir(td)
        try:
            assert engine.lib.TPMLIB_ChooseTPMVersion(1)==0
            assert engine.lib.TPMLIB_MainInit()==0
            for packet in (bytes.fromhex('80010000000c000001440000'),COMMANDS['define'],COMMANDS['increment']):
                assert engine.status(engine.send(packet))==0
            assert engine.read()==1
            run()
        finally:
            engine.lib.TPMLIB_Terminate()
            os.chdir(cwd)

if __name__=='__main__':main()
