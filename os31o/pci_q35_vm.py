"""Actual Secure Boot integration of the R31-N bounded release lifecycle.
External disposable key enrollment, image signing/layout and VM oracle.
TPM counter gate is deliberately NOT connected: no security-complete claim.
"""
from pathlib import Path
import sys,os,struct,hashlib,tempfile,subprocess,contextlib,time,re,ctypes as C
from unittest.mock import patch
from cryptography.hazmat.primitives.asymmetric import rsa,padding
from cryptography.hazmat.primitives import hashes
from tpm_probe import ROOT
from secure_chain import emit_gate
from secure_vm_check import keypair,sign_pe,enrolled
from crypto_check import build
import manager_o,release_n,authority,crypto
from build import Bytes,align
from release_media import make
import vm_release as vm
import release_oracle as rel
import resident_q35
def run(diagnostic_only=False):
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
        def artifact(mode):
            a=Bytes();manager_o.emit(a,mode)
            release_n.emit(a,tuple(map(len,imgs)))
            release_n.emit_signatures(a,tuple(map(len,imgs)),mods[1:],sigs)
            authority.emit(a,mods[0],records,fps)
            emit_gate(a);crypto.emit(a)
            ro=align(0x1000+len(a.raw),4096)
            a.labels['rel_v1']=ro;a.labels['rel_v2']=ro+0x200000
            efi=manager_o.pack(a,b''.join(img.ljust(0x200000,b'\0') for img in imgs),state_bytes=0x224000)
            return sign_pe(efi,tmp,k,c)
        media=[bytes(make(artifact(i),deployment=i==0)) for i in range(6)]
        print('Prepared six disposable signed release media; starting actual VM',flush=True)
        real=subprocess.Popen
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
            return real(args,**kw)
        def op(before,mode,version,old_epoch,new_epoch,accept=True):
            with contextlib.closing(vm.Guest(before,command=media[mode])) as g:
                okay=f'PZREL:VERSION:{version}\r\n'.encode() if accept else b'PZREL:FAIL\r\n'
                serial=g.until(okay,b'PZREL:FAIL\r\n',timeout=25)
                assert okay in serial,serial[-1000:]
                assert (b'PZREL:SUCCESS\r\n' in serial)==accept
                after=g.shutdown()
            expected=before
            if accept and mode in (1,2,3):expected=bytes(rel.expected_after(before,imgs,mode))
            if accept and old_epoch!=new_epoch:
                at=(100003+(new_epoch-1)%2)*512
                expected=expected[:at]+records[new_epoch-1]+expected[at+512:]
            assert after==expected,(mode,len(after))
            print('PASS actual Secure Boot release mode',mode,'accept',accept,'epoch',old_epoch,'->',new_epoch,'full disk exact',flush=True)
            return after
        def resident_probe(target,version):
            # Manager exact readback and its signed-version receipt alone is
            # not proof of resident readiness. Demand the original live SDK
            # oracle and record unqualified chipset/firmware outcome separately.
            with contextlib.closing(vm.Guest(target)) as g:
                marker=f'PZREL:VERSION:{version}\r\n'.encode()
                serial=g.until(marker,b'PZREL:FAIL\r\n',timeout=30)
                assert marker in serial and b'PZREL:SUCCESS\r\n' in serial
                ready=b'Project Zero R31-'+(b'K' if version==1 else b'L')+b' | resident ready | COM1 115200 8N1\r\n'
                try:
                    g.until(ready,b'PZREL:FAIL\r\n',timeout=12)
                    if ready not in g.serial:raise RuntimeError('resident did not reach ready')
                    vm.resident(g,version,full=True)
                    g.qmp('stop')
                    trace=g.log.read_bytes()
                    assert trace[:8]==b'PZLIVE02' and len(trace)==32,trace.hex()
                    base=struct.unpack_from('<Q',trace,8)[0]
                    data=g.memory(base+0x192000,0x3000)
                    magic,count,matches,accepted,status,scans,ident,cls,cmd,hdr,timing,old,ide_count,init=struct.unpack_from('<8s13Q',data)
                    assert (magic,matches,accepted,status,scans,ident,ide_count,init)==(b'PZDEV001',1,0x80003000,0,256,0x70108086,1,1)
                    assert not old&0x80000000 and timing==old|0x80000000
                    devices=[d for bus in g.qmp('query-pci') for d in bus['devices']]
                    assert len(devices)==count
                    assert [(d['slot'],d['function'],d['id']['device'],d['id']['vendor']) for d in devices if d['class_info']['class']==0x101]==[(6,0,0x7010,0x8086)]
                    def mon(cmd):return g.qmp('human-monitor-command',**{'command-line':cmd})
                    def port(addr):
                        out=mon(f'i /w {addr:#x}')
                        # HMP prints "port: value"; no config data writes.
                        values=re.findall(r'0x[0-9a-fA-F]+',out)
                        assert values,out
                        return int(values[-1],16)
                    saved=port(0xcf8)
                    try:
                        out=mon('o /w 0xcf8 0x80003040');assert not out.strip(),out
                        live=port(0xcfc)
                        assert live==timing,(hex(live),hex(timing))
                    finally:
                        out=mon(f'o /w 0xcf8 {saved:#x}');assert not out.strip(),out
                    assert port(0xcf8)==saved
                    print('PASS native PCI timing readback and independent guest config',hex(old),'->',hex(timing),'exact secondary enable only',flush=True)
                    print('PASS exact signed resident SDK live COM1',version,flush=True)
                except (TimeoutError,RuntimeError,AssertionError) as exc:
                    trace=g.log.read_bytes()
                    print('DIAGNOSTIC trace',trace.hex(),flush=True)
                    if len(trace)==32 and trace[:8]==b'PZFAIL02':
                        base=struct.unpack_from('<Q',trace,24)[0]
                        g.qmp('stop')
                        for off in (0x192000,0x192058,0x195000,0x199000):
                            print('GUEST MEMORY',hex(off),g.qmp('human-monitor-command',**{'command-line':f'xp /12gx {base+off:#x}'}),flush=True)
                        print('GUEST PCI',g.qmp('query-pci'),flush=True)
                    raise AssertionError('resident SDK readiness not certified on q35') from exc
                assert g.shutdown()==target
        try:
            with patch.object(subprocess,'Popen',launch):
                blank=media[0]
                # Disabled Secure Boot management media must refuse before writes.
                vm.v.c.VARS=oldvars
                op(blank,1,1,0,0,False)
                vm.v.c.VARS=varfile
                a=op(blank,1,1,0,1)
                if diagnostic_only:
                    resident_probe(a,1)
                    return
                op(a,2,2,1,1,False)
                b=op(a,4,1,1,2)
                c2=op(b,2,2,2,2)
                d1=op(c2,3,1,2,2)
                e=op(d1,2,2,2,2)
                f=op(e,5,2,2,3)
                op(f,3,1,3,3,False)
                resident_probe(a,1)
                resident_probe(f,2)
                for topology,expected_count in (('absent',0),('ambiguous',2)):
                    with contextlib.closing(vm.Guest(a)) as g:
                        g.until(b'PZREL:VERSION:1\r\n',timeout=30)
                        trace=g.wait()
                        magic,code,phase,base=struct.unpack('<8s3Q',trace)
                        assert (magic,code,phase)==(b'PZFAIL02',0x8000000000000015,1)
                        g.qmp('stop')
                        report=g.memory(base+0x192000,0x100)
                        assert struct.unpack_from('<Q',report,0x60)[0]==expected_count
                        assert struct.unpack_from('<Q',report,0x68)[0]==0
                        assert g.memory(base+0x195000,0x7000)==bytes(0x7000)
                        assert g.shutdown()==a
                        print('PASS native PCI fail-closed',topology,'no initialization, ATA untouched',flush=True)
                print('PASS Q35 PIIX3 resident SDK compatibility qualification; TPM anti-replay remains OPEN',flush=True)
        finally:
            vm.v.c.CODE,vm.v.c.VARS=oldcode,oldvars
            vm.K,vm.L=originals
if __name__=='__main__':run(diagnostic_only='--diagnostic-only' in sys.argv)
