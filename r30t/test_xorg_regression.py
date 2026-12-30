"""External regression for the shared lifecycle. Explicitly Xorg, not Xwayland."""
import json
import os
import socket
import subprocess as sp
import tempfile
from pathlib import Path
from owner_xwayland import ROOT, SURFACE, import_baseline, lifecycle, wait_for, stop_process

def main():
    base=import_baseline()
    children=[]
    d=None
    server=None
    steps=[]
    number=next(i for i in range(390,450) if not Path(f"/tmp/.X{i}-lock").exists())
    port=6000+number
    with tempfile.TemporaryDirectory(prefix="pz-xorg-regression-") as path:
        tmp=Path(path)
        cookie=os.urandom(16)
        auth=tmp/"auth"
        with open(auth,"xb",opener=lambda p,flags:os.open(p,flags,0o600)) as f:
            f.write(base.auth_record(cookie,number))
        os.environ.update(DISPLAY=f"127.0.0.1:{number}",XAUTHORITY=str(auth))
        try:
            server=sp.Popen(["Xorg",f":{number}","-config",str(ROOT/"r26e/xorg.conf"),
                             "-noreset","-nolisten","unix","-nolisten","local",
                             "-listen","tcp","-auth",str(auth),"-logfile",str(tmp/"xorg.log"),
                             "-novtswitch","-sharevts"],stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            def ready():
                assert server.poll() is None
                try:
                    with socket.create_connection(("127.0.0.1",port),timeout=.25):
                        return True
                except OSError:
                    return False
            wait_for(ready)
            d=base.NativeDisplay()
            def spawn(value):
                p=base.launch(SURFACE,port,value)
                children.append(p)
                return p
            def disconnect():
                nonlocal d
                d.close(d.d)
                d=None
                stop_process(server)
            lifecycle(base,d,cookie,spawn,disconnect,steps.append)
        finally:
            if d is not None:
                d.close(d.d)
            for p in children:
                stop_process(p)
            stop_process(server)
    print(json.dumps({"status":"PASS_XORG_REGRESSION_ONLY","steps":steps},indent=2))

if __name__=="__main__":
    main()
