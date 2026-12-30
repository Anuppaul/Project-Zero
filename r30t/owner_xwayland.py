#!/usr/bin/env python3
"""External acceptance only. Launch a private rootful Xwayland child on an
authorized Wayland session and exercise the repository's native surface.
Never use, stop or inject test input into the user's existing X server.
"""
import argparse
import ctypes as C
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import socket
import stat
import struct
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SURFACE = ROOT / "r30b/fixtures/surface-demo"
GRAPHICS = ROOT / "r30a/fixtures/graphics-demo"
PINS = {
    SURFACE: "26c9ba3e1a8a31bd6d67ff26a699ea0e5d625e670e9887b9440daf8c9d49df95",
    GRAPHICS: "be26beaa77ed67909720af60135e079a54f85c0fd6ab50fc747506fa2ac68793",
}


class Blocked(Exception):
    pass


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def peer(sock):
    return struct.unpack("3i", sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))


def preflight():
    checks = {}
    issues = []
    xwayland = shutil.which("Xwayland")
    checks["xwayland_executable"] = bool(xwayland)
    if not xwayland:
        issues.append("Xwayland executable unavailable")
    checks["linux_x86_64"] = sys.platform == "linux" and platform.machine() == "x86_64"
    if not checks["linux_x86_64"]:
        issues.append("Linux x86-64 required")
    checks["native_artifacts"] = all(
        p.is_file() and os.access(p, os.X_OK) and hashlib.sha256(p.read_bytes()).hexdigest() == h
        for p,h in PINS.items())
    if not checks["native_artifacts"]:
        issues.append("Pinned executable unavailable, changed or not executable")
    try:
        C.CDLL("libX11.so.6")
        C.CDLL("libXtst.so.6")
        checks["external_xlib_xtst"] = True
    except OSError:
        checks["external_xlib_xtst"] = False
        issues.append("External Xlib/Xtst unavailable")
    checks["named_wayland_display"] = bool(os.environ.get("WAYLAND_DISPLAY"))
    if not checks["named_wayland_display"]:
        issues.append("No authorized named WAYLAND_DISPLAY")
    checks["inherited_wayland_socket"] = "WAYLAND_SOCKET" in os.environ
    if checks["inherited_wayland_socket"]:
        issues.append("Use a named compositor socket rather than an inherited descriptor")
    try:
        with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM):
            checks["unix_socket_creation"] = "available"
    except OSError as exc:
        checks["unix_socket_creation"] = f"errno={exc.errno}"
        issues.append("Ordinary Unix socket creation unavailable")
    return checks, issues, xwayland


def compositor():
    """Prove the selected Wayland socket exists and belongs to this user.
    The credentials themselves are not written to the public receipt.
    """
    name = os.environ["WAYLAND_DISPLAY"]
    if os.path.isabs(name):
        path = Path(name)
    else:
        runtime = os.environ.get("XDG_RUNTIME_DIR")
        if not runtime:
            raise Blocked("XDG_RUNTIME_DIR unavailable")
        if "/" in name or name in (".",".."):
            raise Blocked("Invalid named Wayland display")
        path = Path(runtime) / name
    try:
        st = path.stat()
        if not stat.S_ISSOCK(st.st_mode) or st.st_uid != os.getuid():
            raise Blocked("Wayland socket is not an owned Unix socket")
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as sock:
            sock.settimeout(2)
            sock.connect(str(path))
            pid,uid,_ = peer(sock)
            if pid <= 0 or uid != os.getuid():
                raise Blocked("Wayland peer is not a live same-user compositor")
    except OSError as exc:
        raise Blocked(f"Wayland socket unavailable (errno={exc.errno})") from None


def wait_for(fn,seconds=10):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        result=fn()
        if result:
            return result
        time.sleep(.025)
    raise AssertionError("display/state deadline")


def xserver_connection(number,pid):
    path=f"/tmp/.X11-unix/X{number}"
    sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
    try:
        sock.settimeout(2)
        sock.connect(path)
        require(peer(sock)[:2] == (pid,os.getuid()),"X socket peer is not the isolated Xwayland child")
        sock.setblocking(True)
        return sock
    except BaseException:
        sock.close()
        raise


def launch(number,pid,cookie,children):
    sock=xserver_connection(number,pid)
    try:
        try: keep=os.dup(3)
        except OSError: keep=None
        try:
            os.dup2(sock.fileno(),3)
            p=sp.Popen([str(SURFACE)],stdin=sp.PIPE,stdout=sp.PIPE,stderr=sp.PIPE,pass_fds=(3,))
            children.append(p)
        finally:
            if keep is None:
                if sock.fileno()!=3:
                    os.close(3)
            else:
                os.dup2(keep,3)
                os.close(keep)
        p.stdin.write(cookie)
        p.stdin.close()
        p.stdin=None
        return p
    finally:
        sock.close()


def import_baseline():
    spec=importlib.util.spec_from_file_location("r30b_private_gui",ROOT/"r30b/gui_test.py")
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def stop_process(p):
    if p is None:
        return
    if p.poll() is None:
        p.terminate()
        try: p.wait(timeout=5)
        except sp.TimeoutExpired:
            p.kill()
            p.wait(timeout=5)


def lifecycle(base,d,cookie,spawn,disconnect,passed):
    for wrong in (b"",b"x",bytes(17)):
        p=spawn(wrong)
        require(p.wait(timeout=5)==1 and not d.windows(),"invalid cookie length accepted")
    passed("three invalid cookie lengths refused")
    p=spawn(bytes(a^255 for a in cookie))
    require(p.wait(timeout=5)==3 and not d.windows(),"wrong private cookie accepted")
    passed("incorrect cookie refused")
    def seen():
        require(p.poll() is None,"native surface exited before map")
        wins=d.windows()
        return wins[0] if len(wins)==1 else None
    p=spawn(cookie)
    w=wait_for(seen)
    require(d.geom(w)[2:]==(384,256),"initial geometry differs")
    passed("native window mapped")
    def matches(phase,width,height):
        return d.pixels(w,0,0,width,height)==base.expected(phase,width,height)
    wait_for(lambda:matches(0,384,256))
    passed("initial actual display pixels match native independent frame")
    for phase in (16384,32768,49152,65536,0):
        d.click(w,50,50)
        wait_for(lambda:matches(phase,384,256))
        passed(f"XTEST click phase {phase}")
    d.click(w,50,50)
    wait_for(lambda:matches(16384,384,256))
    for width,height in ((576,384),(200,140),(384,256)):
        d.resize(w,width,height)
        wait_for(lambda:d.geom(w)[2:]==(width,height))
        wait_for(lambda:matches(16384,width,height))
        passed(f"resize exact pixels {width}x{height}")
    d.resize(w,780,300)
    wait_for(lambda:d.geom(w)[2:]==(780,300))
    white=hashlib.sha256(struct.pack("<I",0xffffff)*(780*300)).digest()
    wait_for(lambda:d.pixels(w,0,0,780,300)==white)
    passed("oversized surface cleared within memory bound")
    d.resize(w,384,256)
    wait_for(lambda:d.geom(w)[2:]==(384,256))
    wait_for(lambda:matches(16384,384,256))
    passed("restore retains phase")
    d.redraw(w)
    wait_for(lambda:matches(16384,384,256))
    passed("exposure preserves phase")
    d.click(w,50,50,3)
    require(p.wait(timeout=5)==0 and not p.stdout.read(),"close action failed")
    wait_for(lambda:not d.windows())
    passed("close action removes window")
    p=spawn(cookie)
    w=wait_for(seen)
    wait_for(lambda:matches(0,384,256))
    d.wm_close(w)
    require(p.wait(timeout=5)==0,"WM_DELETE_WINDOW failed")
    wait_for(lambda:not d.windows())
    passed("standard WM_DELETE_WINDOW closes actual window")
    p=spawn(cookie)
    w=wait_for(seen)
    wait_for(lambda:matches(0,384,256))
    disconnect()
    require(p.wait(timeout=5) in (3,4),"server disconnect exit mismatch")
    passed("actual server disconnect bounded exit")

def run(exe,checks,steps):
    compositor()
    checks["same_user_wayland_peer"]=True
    base=import_baseline()
    children=[]
    server=None
    d=None
    previous={k:os.environ.get(k) for k in ("DISPLAY","XAUTHORITY")}
    def passed(label):
        steps.append(label)
    with tempfile.TemporaryDirectory(prefix="pz-xwayland-") as td:
        temp=Path(td)
        # The X server itself reserves this display atomically with its lock.
        # Never delete lockfiles belonging to another server.
        number=next((i for i in range(97,200)
                      if not Path(f"/tmp/.X{i}-lock").exists()
                      and not Path(f"/tmp/.X11-unix/X{i}").exists()),None)
        if number is None:
            raise Blocked("No candidate private X display number")
        cookie=os.urandom(16)
        auth=temp/"authority"
        with open(auth,"xb",opener=lambda p,flags:os.open(p,flags,0o600)) as f:
            f.write(base.auth_record(cookie,number))
        # Rootful Xwayland gives its own private X root inside a distinct Wayland
        # surface. The real compositor remains owned by the user's session.
        try:
            server=sp.Popen([exe,f":{number}","-geometry","1024x768",
                             "-noreset","-nolisten","tcp","-auth",str(auth)],
                            stdin=sp.DEVNULL,stdout=sp.DEVNULL,stderr=sp.DEVNULL)
            def ready():
                if server.poll() is not None:
                    raise Blocked(f"Private rootful Xwayland exited ({server.returncode})")
                try:
                    with xserver_connection(number,server.pid):
                        return True
                except OSError:
                    return False
            wait_for(ready,15)
            require(Path(f"/proc/{server.pid}/exe").resolve()==Path(exe).resolve(),"X socket peer executable mismatch")
            checks["private_server_identity"]=True
            passed("Actual private rootful Xwayland connected to authorized Wayland compositor")
            # libX11 may select the abstract Unix endpoint ahead of pathname.
            with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as abstract:
                abstract.settimeout(2)
                try:
                    abstract.connect("\0"+f"/tmp/.X11-unix/X{number}")
                    require(peer(abstract)[:2]==(server.pid,os.getuid()),"X abstract socket peer mismatch")
                except OSError as exc:
                    if exc.errno not in (2,111): raise
            os.environ.update(DISPLAY=f":{number}",XAUTHORITY=str(auth))
            d=base.NativeDisplay()
            # Prove Xlib actually opened the same owned peer. Otherwise stop
            # before any event injection even if another display has a similar window.
            fn=d.x.XConnectionNumber
            fn.argtypes=[C.c_void_p]
            fn.restype=C.c_int
            with socket.socket(fileno=os.dup(fn(d.d))) as sock:
                require(peer(sock)[:2]==(server.pid,os.getuid()),"Xlib connected to an unexpected server")
            passed("Xlib connected to isolated Xwayland peer using private authority")
            def disconnect():
                nonlocal d
                d.close(d.d)
                d=None
                stop_process(server)
            lifecycle(base,d,cookie,
                      lambda value:launch(number,server.pid,value,children),
                      disconnect,passed)
        finally:
            if d is not None:
                d.close(d.d)
            for p in children:
                stop_process(p)
            stop_process(server)
            for k,v in previous.items():
                if v is None: os.environ.pop(k,None)
                else: os.environ[k]=v


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--run",action="store_true",help="authorize the private nested Xwayland test window on this Wayland desktop")
    ap.add_argument("--output",type=Path,help="save the public receipt without display paths or cookies")
    args=ap.parse_args()
    checks,issues,exe=preflight()
    steps=[]
    status="BLOCKED"
    code=2
    if not issues:
        if not args.run:
            status="READY_FOR_AUTHORIZED_RUN"
            code=3
        else:
            try:
                run(exe,checks,steps)
                status="PASS_ROOTFUL_XWAYLAND"
                code=0
            except Blocked as exc:
                issues.append(str(exc))
            except AssertionError as exc:
                status="FAIL"
                code=1
                issues.append(str(exc))
            except sp.TimeoutExpired:
                status="FAIL"
                code=1
                issues.append("native process deadline exceeded")
            except (OSError,ValueError) as exc:
                status="FAIL"
                code=1
                issues.append(type(exc).__name__)
    result={"status":status,"profile":"private rootful Xwayland on named Wayland compositor",
            "checks":checks,"completed_steps":steps,"issues":issues,
            "artifact_sha256":{str(p.relative_to(ROOT)):h for p,h in PINS.items()}}
    receipt=json.dumps(result,indent=2)+"\n"
    if args.output:
        args.output.write_text(receipt)
    print(receipt,end="")
    return code

if __name__=="__main__":
    raise SystemExit(main())
