"""Actual QEMU integration harness; only disposable in-memory disk copies."""
from pathlib import Path
import os,sys,time,struct,subprocess,contextlib,hashlib,select
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31k'))
import vm_check as v
import app_check as ac
import payload
K=(ROOT/'os31k/BOOTX64.EFI').read_bytes()
L=(HERE/'RESIDENT-L.EFI').read_bytes()
PZFS=ac.volume(ac.files(ac.packages()))
def digest(b):return hashlib.sha256(b).hexdigest()
class Guest(v.Guest):
    """Manager boot on IDE0; separate target on IDE1 for management modes.
    Resident OS keeps its already-qualified PZFS disk on secondary master.
    No snapshot for target, so process loss/reboot sees real persisted writes.
    """
    def __init__(self,target,command=None,ram=256,debug=False,second_target=None,read_only=False,vga='std'):
        self.target_initial=target;self.command_initial=command;self.serial=bytearray()
        v.c.IMG=command if command is not None else target
        real=subprocess.Popen
        def launch(args,**kw):
            path=kw['cwd'];self.target_disk=path/'target.img'
            self.target_disk.write_bytes(target)
            idx=args.index('format=raw,if=ide,index=0,snapshot=on,file=esp.img')
            if command is None:
                args[idx]='format=raw,if=ide,index=0,cache=writeback,file=target.img'
                if read_only:args[idx]+=',readonly=on'
            else:
                # OVMF explicitly boots operation media first; disk 1 is target.
                args[idx-1:idx+1]=['-drive','if=none,id=operation,format=raw,snapshot=on,file=esp.img','-device','ide-hd,bus=ide.0,unit=0,drive=operation,bootindex=1',
                    '-drive','if=none,id=rel,format=raw,cache=writeback,file=target.img'+(',readonly=on' if read_only else ''),'-device',('virtio-blk-pci,drive=rel,bootindex=2' if read_only else 'ide-hd,bus=ide.0,unit=1,drive=rel,bootindex=2')]
            if second_target is not None:
                (path/'other.img').write_bytes(second_target)
                args+=['-drive','if=none,id=other,format=raw,cache=writeback,file=other.img','-device','ide-hd,bus=ide.1,unit=1,drive=other,bootindex=3']
            return real(args,**kw)
        with patch.object(subprocess,'Popen',launch):
            super().__init__(ram,debug,initial=PZFS,nic='absent',vga=vga)
    def until(self,*markers,timeout=30):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if any(x in self.serial for x in markers):return bytes(self.serial)
            if self.proc.poll() is not None:break
            if select.select([self.rx],[],[],.05)[0]:
                self.serial.extend(os.read(self.rx,65536))
        raise TimeoutError((markers,self.serial[-2048:],self.log.read_bytes(),self.proc.poll()))
    def shutdown(self,kill=False):
        if self.proc.poll() is None:
            if kill:self.proc.kill()
            else:self.qmp('quit')
        status=self.proc.wait(timeout=10)
        assert status==(-9 if kill else 0),status
        result=self.target_disk.read_bytes()
        assert self.disk.read_bytes()==PZFS
        if self.command_initial is not None:assert (self.base/'esp.img').read_bytes()==self.command_initial
        return result
    def close(self):
        if self.proc.poll() is None:
            self.qmp('quit');self.proc.wait(timeout=5)
        self.release()

def resident(g,version,full=True):
    v.c.EFI=K if version==1 else L
    v.READY=v.c.READY=b'Project Zero R31-'+(b'K' if version==1 else b'L')+b' | resident ready | COM1 115200 8N1\r\n'
    out=g.until(v.READY)
    assert b'Apps 2/3\r\n' in out,out
    if full:
        p,base,sections,bounds,*_=v.ready(g)
        ac.loader(g,p,7,[1,1,1]);ac.sc.check(g,p,7,ac.packages(),variant='default');ac.service(g,p,7,'fault')
        ac.check_screen(g,p,7,2)
        g.qmp('cont')
    assert os.write(g.tx,b'*')==1
    assert struct.unpack('<8s3Q',v.c.readn(g.rx,32))==(b'PZACK002',42,1,5377)
    print('PASS selected resident version',version,'actual SDK apps and live COM1; full oracle',full)

def boot(target,version,full=True,ram=256):
    t=time.perf_counter()
    with contextlib.closing(Guest(target,ram=ram)) as g:
        resident(g,version,full);result=g.shutdown()
        assert result==target,'boot mode wrote target'
    print(f'PASS boot v{version} {ram}MiB; {time.perf_counter()-t:.3f}s wall; entire target unchanged')

if __name__=='__main__':
    print('VM release harness ready')
