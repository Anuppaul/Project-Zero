"""External continuous desktop workload. No host VM stops in the measured window."""
import argparse,contextlib,hashlib,io,json,os,signal,tempfile,time
from pathlib import Path
from unittest.mock import patch
from lab43d import host,lab,platform
import audit40
from resources43d import snapshot

DAY=86400
BLOCKED={'STOP','RESUME','RESET','SUSPEND','WAKEUP','SHUTDOWN','GUEST_PANICKED',
         'BLOCK_IO_ERROR','WATCHDOG','POWERDOWN','SUSPEND_DISK'}

def require(condition,detail):
    if not condition:raise RuntimeError(detail)

def digest(path):
    with path.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()

class Journal:
    def __init__(self,file):
        self.file=file
        self.previous='00'*32
        self.index=0
    def add(self,kind,**fields):
        row=dict(kind=kind,seq=self.index,mono_ns=time.monotonic_ns(),utc_ns=time.time_ns(),**fields)
        raw=json.dumps(row,separators=(',',':'),sort_keys=True).encode()
        self.previous=hashlib.sha256(bytes.fromhex(self.previous)+raw).hexdigest()
        self.file.write(self.previous.encode()+b' '+raw+b'\n')
        self.file.flush()
        os.fsync(self.file.fileno())
        self.index+=1
        print('RECORD',kind,self.index,fields.get('cycles',0),fields.get('elapsed_ns',0),self.previous,flush=True)

@contextlib.contextmanager
def continuous(g):
    # Drain the setup events before admission. Detect QEMU state transitions
    # through the same QMP event stream used for all workload observations.
    require(g.qmp('query-status')['running'],'VM did not enter running state')
    receive,query=g.receive,g.qmp
    def checked():
        obj=receive()
        require(obj.get('event') not in BLOCKED,('interrupted VM',obj))
        return obj
    def observe(cmd,**kw):
        require(cmd not in {'stop','cont','system_reset','quit'},('control inside measurement',cmd))
        return query(cmd,**kw)
    with patch.object(g,'receive',checked),patch.object(g,'qmp',observe):
        yield
        require(g.qmp('query-status')['running'],'VM stopped before end')

def workload(g,x,ps,gen,seconds,n,accel,journal,initial):
    receipt=g.log.read_bytes()
    assert len(receipt)==32 and receipt[:8]==b'PZLIVE02'
    cpus=g.qmp('query-cpus-fast')
    threads=sorted(c['thread-id'] for c in cpus)
    assert len(set(threads))==len(threads)==n
    def sample():
        return (x.u(lab.STATE+8),x.u(lab.STATE+32),x.u(lab.M+64))
    def check():
        assert g.log.read_bytes()==receipt and g.proc.poll() is None
        assert g.qmp('query-status')['running']
        assert sorted(c['thread-id'] for c in g.qmp('query-cpus-fast'))==threads
        host.vtpm.check(g.qmp,accel,'tpm-tis')
        for d in ('release','rescue'):assert lab.counters(g,d)[0]==0
        assert not x.u(lab.STATE+40) and x.u(lab.LIVE)==2
    def tally(value):
        x.wait(lambda:not x.u(lab.STATE) and not x.u(lab.LIVE+24),'live app redraw')
        with contextlib.redirect_stdout(io.StringIO()):
            assert audit40.live(g,x.p,2,ps[lab.T1],value)==gen
    with continuous(g):
        check()
        first,restarts,beat=sample()
        def resources():
            return snapshot(g,Path(journal.file.name).parent)
        journal.add('begin',accel=accel,seconds=seconds,cpus=n,pid=g.proc.pid,
                    resources=resources(),catalog=x.oracle.digest().hex(),screen=initial,
                    qemu_version=g.ident['qemu'],threads=threads,tpm='tpm-tis',
                    receipt=receipt.hex(),frames=first,restarts=restarts,beat=beat,generation=gen)
        begin=time.monotonic_ns()
        last=begin
        count=checks=worst=0
        old=first
        while True:
            start=time.monotonic_ns()
            x.key('up',True)
            tally(1)
            x.key('down',True)
            tally(0)
            if count%10==0:
                prior,r,_=sample()
                x.send('f12',True)
                time.sleep(.08)
                x.send('f12',False)
                x.wait(lambda:x.u(lab.STATE+32)==r+1 and x.u(lab.STATE+8)>prior,'restart')
                x.menu()
                x.key('s')
                x.key('s')
                x.key('esc')
                tally(0)
                checks+=1
            frames,recovered,b=sample()
            assert frames>old and recovered==restarts+checks
            assert x.u(lab.LIVE)==2 and not x.u(lab.STATE+40)
            count+=1
            old=frames
            now=time.monotonic_ns()
            worst=max(worst,now-start)
            end=now-begin>=seconds*10**9
            if now-last>=15*10**9 or end:
                check()
                assert (b-beat)&0xffffffff and now-last<90*10**9
                journal.add('sample',resources=resources(),cycles=count,edits=count*2,frames=frames,beat=b,
                            restarts=recovered,elapsed_ns=now-begin,worst_ns=worst)
                last,beat=now,b
            if end:break
    return count,now-begin

def exercise(path,n,accel,seconds,journal):
    mod,ps=lab.packages()
    with lab.Service() as srv:
        raw,img,l=lab.init(path,n,mod,ps,srv)
        state=str(path/'tpm')
        def media():return [digest(path/name) for name in ('release.img','rescue.img')]
        original=media()
        expected=lab.anchor42(lab.initial(img))
        journal.add('seed',efi=lab.t.sha(img),disks=original,release=expected.hex())
        with lab.vm(path,n,raw) as g,patch.object(lab.m,'stats',lambda g:lab.counters(g,'work')):
            x=lab.Build(g,*lab.boot(g,path,0),ps,srv)
            x.setup(raw)
            x.select(0)
            x.apply(lab.T1)
            gen=x.launch_app(2,2,lab.T1,0)
            lab.private(x,True)
            initial=x.frame()
            count,elapsed=workload(g,x,ps,gen,seconds,n,accel,journal,initial)
            assert x.frame()==initial
            x.check()
            lab.private(x,True)
            x.stop()
            assert len(g.log.read_bytes())==32
        release,catalog=lab.enroll(state),lab.m.nv(state)
        disks=media()
        assert disks==original and release==expected and catalog==x.oracle.digest()
        journal.add('end',cycles=count,elapsed_ns=elapsed,release=release.hex(),catalog=catalog.hex(),
                    disks=disks,screen=initial)
        print('PASS',accel,'uninterrupted seconds',elapsed/1e9,'edits',2*count,'both disks and TPM indices',flush=True)

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('--seconds',type=int,default=DAY)
    cli.add_argument('--cpus',type=int,choices=[1,2,4,8],default=2)
    cli.add_argument('--accel',choices=['tcg','kvm'],default='kvm')
    cli.add_argument('journal',type=Path)
    opts=cli.parse_args()
    if opts.seconds<1:cli.error('positive duration required')
    def interrupted(signum,frame):
        raise KeyboardInterrupt('worker interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    with platform(opts.accel),opts.journal.open('xb') as fp:
        journal=Journal(fp)
        try:
            with tempfile.TemporaryDirectory() as td,lab.profile():
                exercise(Path(td),opts.cpus,opts.accel,opts.seconds,journal)
        except BaseException as err:
            journal.add('failed',error=type(err).__name__)
            raise
if __name__=='__main__':main()
