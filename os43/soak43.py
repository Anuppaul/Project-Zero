"""Real elapsed guest load. Every cycle must meet all observations."""
import sys,time,tempfile,argparse
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os42'))
from check42 import Build,T1,packages,Service,profile,prepare,machine,boot,patch,m,counters,private,STATE,M,LIVE,abi,t,initial,enroll,anchor42

def exercise(path,seconds,n,baseline):
    if baseline:init,vm=prepare,machine
    else:
        from lab43 import init,vm
    mod,ps=packages()
    with Service() as srv:
        raw,img,l=init(path,n,mod,ps,srv)
        before=t.sha((path/'release.img').read_bytes())
        with vm(path,n,raw) as g,patch.object(m,'stats',lambda g:counters(g,'work')):
            x=Build(g,*boot(g,path,0),ps,srv)
            x.setup(raw);x.frame();x.select(0);x.apply(T1)
            gen=x.launch_app(2,2,T1,0)
            private(x,True)
            x.frame()
            begin=time.monotonic();count=0;old=x.u(STATE+8)
            first=old;restarts=x.u(STATE+32);heartbeat=x.u(M+64)
            worst=0;checks=0
            print('START',('R42' if baseline else 'R43'),n,'vCPUs, seconds requested',seconds,'frames',first,flush=True)
            while time.monotonic()-begin<seconds:
                start=time.monotonic()
                x.key('up',True);assert x.app(2,T1,1)==gen
                x.key('down',True);assert x.app(2,T1,0)==gen
                if not count%10:
                    ref=x.frame()
                    r=x.u(STATE+32);frames=x.u(STATE+8)
                    x.send('f12',True);time.sleep(.08);x.send('f12',False)
                    x.wait(lambda:x.u(STATE+32)==r+1 and x.u(STATE+8)>frames,'service restart')
                    assert x.frame()==ref
                    x.menu();x.key('s');x.frame();x.key('s');x.key('esc')
                    assert x.app(2,T1,0)==gen
                    x.frame();x.check();private(x,True)
                    assert not counters(g,'release')[0]
                    if not baseline:assert not counters(g,'rescue')[0]
                    assert x.u(M+64)>heartbeat
                    heartbeat=x.u(M+64);checks+=1
                assert x.u(STATE+8)>old and not x.u(STATE+40) and x.u(LIVE)==2
                old=x.u(STATE+8);count+=1
                worst=max(worst,time.monotonic()-start)
                if not count%20:print('SAMPLE',count,round(time.monotonic()-begin,3),'frames',old,'restart',x.u(STATE+32)-restarts,flush=True)
            elapsed=time.monotonic()-begin
            assert x.u(STATE+32)==restarts+checks
            x.check();x.stop()
            assert g.log.stat().st_size==32 and t.sha((path/'release.img').read_bytes())==before
            assert not counters(g,'release')[0]
        assert enroll(str(path/'tpm'))==anchor42(initial(img)) and m.nv(str(path/'tpm'))==x.oracle.digest()
        print('PASS elapsed',round(elapsed,3),'cycles',count,'edits',count*2,'frames',old-first,
              'restart checks',checks,'longest cycle s',round(worst,3),'no reboot, disk and TPM verified')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('--seconds',type=int,default=86400)
    cli.add_argument('--cpus',type=int,choices=(1,2,4,8),default=2)
    cli.add_argument('--baseline',action='store_true')
    opts=cli.parse_args()
    assert opts.seconds>0 and __debug__
    with tempfile.TemporaryDirectory() as tmp,profile():exercise(Path(tmp),opts.seconds,opts.cpus,opts.baseline)
