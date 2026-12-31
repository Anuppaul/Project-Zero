"""Delayed NBD flush, true EIO, withheld completion and cold retry."""
from lab43c import code,fixture,lab
from volatile43 import cached,cut
import argparse,contextlib,subprocess,re
from unittest.mock import patch
import struct,tempfile,threading,time
from pathlib import Path

class Flush:
    """Delay only the persistence of the dirty NBD device. Drop on a cut."""
    def __init__(self,path,delay):
        self.path=path
        self.delay=delay
        self.started=threading.Event()
        self.drop=threading.Event()
        self.start=None
    def write_bytes(self,data):
        assert not self.started.is_set()
        self.start=time.monotonic()
        self.started.set()
        if self.drop.wait(90 if self.delay is None else self.delay):
            raise ConnectionResetError('power cut')
        assert self.delay is not None
        return self.path.write_bytes(data)

@contextlib.contextmanager
def observe_timeout(l,enabled):
    if not enabled:
        yield
        return
    launch=subprocess.Popen
    def trace(args,**kw):
        if '-machine' in args:
            # Only log the error entry in this extra diagnostic boot.
            # Match page-aligned firmware placements in the lab image window.
            filt=','.join(hex(base+l['disk42_bad'])+'+1' for base in range(0xd600000,0xd700000,4096))
            args=args+['-dfilter',filt]
        return launch(args,**kw)
    with patch.object(subprocess,'Popen',trace):yield

def witness(g,l,img):
    # Read live registers while the backend withholds completion. QMP
    # stop would first drain the very I/O under observation.
    g.qmp('human-monitor-command',**{'command-line':'log cpu'})
    samples=[]
    for _ in range(80):
        r=g.regs()
        base=r['R15']-l['report']
        if l['disk42_poll']<=r['RIP']-base<l['disk42_bad'] and r['RAX']&128:
            if not samples:
                wait,flush=struct.unpack('<QQ',g.memory(r['RSP'],16))
                assert flush-base==l['boot43_done']
                assert l['disk42_complete']<wait-base<l['disk42_ok']
                for ret,name in ((wait,'disk42_wait'),(flush,'disk42_complete')):
                    off=ret-base-3072
                    assert img[off-5]==232 and ret-base+struct.unpack_from('<i',img,off-4)[0]==l[name]
            assert 0<r['RCX']<=1048576 and r['RDX']&65535==0x3f6
            if not samples or r['RCX']<samples[-1]:samples.append(r['RCX'])
            if len(samples)==3:break
        time.sleep(.003)
    assert len(samples)==3,samples
    print('TRACE pending RCX',*samples,'alt',hex(r['RAX']&255),
          'DX',hex(r['RDX']&65535),'returns',hex(wait-base),hex(flush-base),flush=True)
    g.wait()
    g.qmp('human-monitor-command',**{'command-line':'log none'})
    log=(g.base/'exceptions.log').read_text()
    pc=base+l['disk42_bad']
    matches=re.findall(r'RAX=([0-9a-f]+) RBX=[0-9a-f]+ RCX=([0-9a-f]+) RDX=([0-9a-f]+)[^\n]*\n(?:[^\n]*\n){3}RIP=%016x'%pc,log)
    print('TRACE bad',hex(pc-base),'RAX RCX RDX',matches,flush=True)
    assert any(int(ax,16)&128 and not int(cx,16) and int(dx,16)&65535==0x3f6 for ax,cx,dx in matches)

def trial(path,original,control=False):
    with lab.Service() as s:
        raw,img,l=lab.init(path,1,*lab.packages(),s)
        disk=path/'release.img'
        copy=path/'rescue.img'
        seed=disk.read_bytes()
        archive=copy.read_bytes()
        damage=bytearray(seed)
        damage[lab.bank_offset(0)+2048]^=1
        state=str(path/'tpm')
        anchor=lab.anchor42(lab.initial(img))
        catalog=lab.Oracle(raw).digest()
        assert lab.m.nv(state)==catalog
        cases=[('eio',0,False),('slow',2,not original)]
        cases+=([('trace',None,False)] if original else
                [('wrap',5.25,True),('timeout',None,False)])
        if not original or control:cases.extend([('retry',0,True),('clean',0,True)])
        for case,delay,live in cases:
            if case!='clean' and disk.read_bytes()!=damage:disk.write_bytes(damage)
            hold=Flush(disk,delay)
            with observe_timeout(l,case=="trace"),cached(path,raw,fail_flush=case=='eio') as (g,primary,mirror):
                primary.file=hold
                try:
                    if case=='trace':
                        assert hold.started.wait(65)
                        witness(g,l,img)
                    record=g.wait()
                    elapsed=time.monotonic()-hold.start if hold.start is not None else 0
                    mark,x,y,z=struct.unpack('<8sQQQ',record)
                    print('CASE',case,'record',record.hex(),'flush_s',round(elapsed,4),
                          'primary',primary.stats(),'failed',primary.failed,'mirror',mirror.stats(),flush=True)
                    assert mark==(b'PZLIVE02' if live else b'PZFAIL02')
                    assert (b'PZ43:RESTORED' in lab.serial(path))==(case!='clean')
                    assert primary.failed==int(case=='eio') and mirror.stats()==(0,0,0)
                    assert primary.ram==seed and mirror.ram==archive
                    if case=='clean':assert primary.stats()==(0,0,0)
                    elif live:assert primary.stats()==(lab.abi.BANK,1,0) and elapsed>=delay
                    else:
                        assert x==0x8000000000000015 and primary.stats()==(lab.abi.BANK,0,lab.abi.BANK)
                        if case=='slow':assert 0<elapsed<delay
                    if not original:
                        p=x if live else z
                        diag=struct.unpack('<4sIQ6I',g.memory(p+code.DIAG,40))
                        magic,device,ret,status,mask,ticks,wraps,reason,port=diag
                        print('NATIVE',case,'return',hex(ret-p+l['report']),'status',hex(status),
                              'ticks',ticks,'wraps',wraps,'reason',reason,'timer',hex(port),flush=True)
                        assert magic==b'ATAC' and device==mask==0 and port==0xb008
                        assert l['disk42_complete']<ret-p+l['report']<l['disk42_ok']
                        assert reason=={'eio':2,'timeout':3}.get(case,0)
                        if case=='eio':assert status&33 and not status&128
                        elif case=='timeout':assert status&128 and ticks>=code.BUDGET and wraps>=1
                        else:
                            assert status&0xe9==0x40 and ticks<code.BUDGET
                            if delay:assert ticks>(delay-.25)*code.HZ
                            if case=='wrap':assert wraps>=1
                    if live:lab.boot(g,path,0)
                    cut(g)
                finally:hold.drop.set()
            assert disk.read_bytes()==(seed if live else damage) and copy.read_bytes()==archive
            assert lab.enroll(state)==anchor and lab.m.nv(state)==catalog
            print('PASS',case,'cold media, release and catalog TPM indices',flush=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--profile',choices=['both','legacy','fixed'],default='both')
    cli.add_argument('--control',action='store_true',help='also require an unthrottled legacy retry')
    args=cli.parse_args()
    for old in {'both':(True,False),'legacy':(True,),'fixed':(False,)}[args.profile]:
        print('PROFILE','legacy' if old else 'R43-C',flush=True)
        with fixture(old),tempfile.TemporaryDirectory() as tmp,lab.profile():
            trial(Path(tmp),old,args.control)
