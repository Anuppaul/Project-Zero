"""Private authenticated real Xorg; no local target or human witness claim."""
import os,pathlib,socket,subprocess as sp,tempfile
import desktop_test as A
def main():
    with tempfile.TemporaryDirectory() as tmp:
        t=pathlib.Path(tmp);cookie=os.urandom(16)
        n=next(i for i in range(97,200) if not pathlib.Path(f'/tmp/.X{i}-lock').exists());port=6000+n
        auth=t/'auth';auth.write_bytes(A.G.auth_record(cookie,n));auth.chmod(0o600)
        os.environ.update(DISPLAY=f'127.0.0.1:{n}',XAUTHORITY=str(auth))
        root=t/'result';root.mkdir(mode=0o700)
        with (t/'server.log').open('wb') as log:
            p=sp.Popen(['Xorg',f':{n}','-config',str(A.G.R/'xorg.conf'),'-noreset','-nolisten','unix','-nolisten','local','-listen','tcp','-auth',str(auth),'-logfile',str(t/'xorg.log'),'-novtswitch','-sharevts'],stdout=log,stderr=log)
            try:
                def ready():
                    if p.poll() is not None:raise RuntimeError('private Xorg startup failed')
                    try:socket.create_connection(('127.0.0.1',port),timeout=.2).close();return True
                    except OSError:return False
                A.G.wait(ready,8)
                def connect():
                    s=socket.create_connection(('127.0.0.1',port),timeout=3);s.settimeout(None);return s
                obs=A.run(root,connect,cookie)
                assert obs['status']=='AUTOMATED_DESKTOP_PASS',obs
                assert not obs['physical_witness'] and not obs['gate_promoted'] and not (root/'manifest.json').exists()
                print('private authenticated Xorg both native workflows verified; no owner acceptance')
            finally:
                if p.poll() is None:p.terminate();p.wait(timeout=5)
if __name__=='__main__':main()
