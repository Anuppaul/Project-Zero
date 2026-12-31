"""Secure Boot policy transactions on fresh QEMU and swtpm processes."""
import native43b as native
import contextlib,hashlib,os,struct,subprocess,tempfile,time,sys
from pathlib import Path
from unittest.mock import patch
import vtpm,tpm_vm_check,counter_vm as lab
from tpm_probe import COMMANDS
sys.path.append(str(native.ROOT/'os33f'))
import tpm_lab

# Host readback is always offline, outside QEMU's exclusive swtpm lifetime.
# Only disposable fixtures are provisioned. The manager has no DefineSpace.
def inspect(state,wrong=False):
    with tpm_lab.wire(str(state),False) as sock:
        sock.settimeout(8)
        def send(packet):
            sock.sendall(packet)
            def take(n):
                data=bytearray()
                while len(data)<n:
                    part=sock.recv(n-len(data))
                    if not part:raise EOFError
                    data.extend(part)
                return bytes(data)
            head=take(10)
            length,rc=struct.unpack_from('>II',head,2)
            assert 10<=length<=512 and rc==0,head.hex()
            return head+take(length-10)
        send(bytes.fromhex('80010000000c000001440000'))
        if wrong:
            # The same lab handle, but ordinary NV storage instead of a counter.
            from tpm_probe import cmd,OWNER,INDEX
            public=struct.pack('>IHIHH',INDEX,11,0x02020002,0,8)
            send(cmd(0x12a,[OWNER],b'\0\0\0\x0e'+public))
            send(cmd(0x137,[OWNER,INDEX],struct.pack('>HQH',8,1,0)))
        pub=send(native.NV_PUBLIC)
        assert (pub==native.EXPECTED)==(not wrong)
        reply=send(COMMANDS['read'])
        assert len(reply)==29 and reply[:16]==bytes.fromhex('80020000001d000000000000000a0008') and reply[24:]==bytes.fromhex('0000010000')
        send(bytes.fromhex('80010000000c000001450000'))
        return int.from_bytes(reply[16:24],'big')

def cut_adapter(position):
    # Two separate signed test images. The ordinary profile contains no stops.
    def emit(a):
        class Stop:
            raw=a.raw
            h=staticmethod(a.h)
            r=staticmethod(a.r)
            def l(self,label):
                a.l(label)
                if (position,label) not in (('before','admitted_increment'),('after','ct_guid_jump')):return
                if position=='after':
                    # EBX=0 only on the increment path. SubmitCommand returned
                    # success, but its TPM response has not been parsed yet.
                    a.h('85db');a.r('0f85','cut_skip')
                a.r('488d0d','cut_notice');a.r('e8','rel_receipt')
                a.h('fa f4 ebfd');a.l('cut_skip')
        native.emit(Stop())
        a.l('cut_notice');a.raw.extend(b'PZ43B:CUT\r\n\0')
    return emit

def check(artifact,imgs,policy,configure):
    vm=lab.vm
    with tempfile.TemporaryDirectory() as td:
        state=Path(td)/'tpm'
        empty=Path(td)/'empty'
        wrong=Path(td)/'ordinary'
        for directory in (state,empty,wrong):directory.mkdir(mode=0o700)
        media=[bytes(lab.make(artifact(i,native.emit),deployment=i==0)) for i in range(6)]
        cuts={when:bytes(lab.make(artifact(i,cut_adapter(when)),deployment=False))
              for when,i in [('before',4),('after',5)]}
        blank=media[0]
        assert inspect(wrong,True)==1
        print('PASS independent ordinary NV fixture reads 1 at the same handle')
        def boot(title,disk,mode,expected,epoch,version=None,*,storage=state,cut=None,
                 model='tpm-tis',phase=4):
            start=time.monotonic()
            cmd=cuts[cut] if cut else (media[mode] if mode else None)
            print('START',title,flush=True)
            with vtpm.device(storage,model) as (devices,fds):
                def launch(args,**kw):
                    kw['pass_fds']=(*kw.get('pass_fds',()),*fds)
                    return configure(args+devices,**kw)
                with patch.object(subprocess,'Popen',launch),contextlib.closing(vm.Guest(disk,command=cmd)) as g:
                    vtpm.check(g.qmp,'tcg',model if storage else None)
                    out=g.until(b'PZREL:VERSION:1\r\n',b'PZREL:VERSION:2\r\n',b'PZREL:FAIL\r\n',b'PZ43B:CUT\r\n',timeout=90)
                    assert b'PZREL:TARGET' in out,out[-150:]
                    if not version or mode:
                        g.qmp('stop')
                        base=g.regs()['R15']
                        auth=struct.unpack('<7q',g.memory(base+0x220000,56))
                        seen,calls=struct.unpack('<II',g.memory(base+native.PHASE,8))
                        print('NATIVE phase',seen,'checks',calls,'epoch/mask',auth[:2],'stage/result',auth[5:],flush=True)
                        assert seen==phase,(phase,seen,auth,out[-140:])
                        if phase==4:assert calls>0
                        else:assert calls==0
                    if cut:
                        assert b'PZ43B:CUT' in out and auth[5]==3 and calls==4
                        assert b'PZREL:SUCCESS' not in out and b'PZREL:FAIL' not in out
                        after=g.shutdown(kill=True)
                    elif version:
                        assert b'PZREL:SUCCESS' in out and f'PZREL:VERSION:{version}\r\n'.encode() in out
                        if mode:
                            assert auth[0]==epoch and auth[6]==0
                            if mode in (4,5):assert calls==5 and auth[5]==5
                        else:vm.resident(g,version,full=True)
                        after=g.shutdown()
                    else:
                        assert b'PZREL:FAIL' in out and b'PZREL:SUCCESS' not in out
                        if phase in (1,2,3):assert auth[:3]==(0,0,0) and auth[6]!=0
                        elif phase==0:assert auth[6]==-74
                        else:assert auth[6] in (-13,0)
                        after=g.shutdown()
                    assert after==expected,title
            if storage==state and epoch is not None:assert inspect(state)==epoch
            print('PASS',title,'NV',epoch,'target',hashlib.sha256(after).hexdigest(),
                  'seconds',round(time.monotonic()-start,3),flush=True)
            return after

        boot('absent device',blank,1,blank,None,storage=None,phase=1)
        boot('undefined counter',blank,1,blank,None,storage=empty,phase=3)
        boot('ordinary NV rejected',blank,1,blank,None,storage=wrong,phase=3)
        for op in ('define','increment'):
            assert tpm_vm_check.boot(op,state)==(0,0)
        assert inspect(state)==1
        a=boot('install A',blank,1,policy(bytes(lab.rel.expected_after(blank,imgs,1)),1),1,1)
        b=policy(a,2)
        staged=boot('cut before increment',a,4,b,1,cut='before')
        boot('staging cannot enable B',staged,2,staged,1)
        boot('staged boots A',staged,0,staged,1,1)
        boot('rotate once',staged,4,b,2,1)
        boot('older epoch 1 denied',a,0,a,2)
        c=boot('install B',b,2,bytes(lab.rel.expected_after(b,imgs,2)),2,2,model='tpm-crb')
        f=policy(c,3)
        boot('cut after increment before parsing',c,5,f,3,cut='after')
        boot('no duplicate revocation',f,5,f,3)
        boot('older epoch 2 denied',c,0,c,3)
        boot('revoked A denied',f,3,f,3)
        bad=bytearray(f);bad[100003*512+178]^=1
        boot('damaged policy',bytes(bad),0,bytes(bad),3,phase=0)
        boot('fresh replacement denied',f,0,f,None,storage=empty,phase=3)
        boot('recovered B',f,0,f,3,2)
        assert inspect(state)==3
        print('PASS signed TCG2 transactions 17 cases, two cuts, exact target disks, both SDK boots, NV 1 -> 2 -> 3')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    lab.run(check)
