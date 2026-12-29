"""Native window startup negative scenarios using explicit local TCP peers."""
import os,socket,subprocess,struct,time,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
EXE=HERE/"fixtures/surface-demo"
def pair():
    s=socket.socket();s.bind(("127.0.0.1",0));s.listen(1)
    a=socket.create_connection(s.getsockname());b,_=s.accept();s.close();b.settimeout(5);return a,b
def launch(fd,data):
    try:keep=os.dup(3)
    except OSError:keep=None
    os.dup2(fd,3)
    try:p=subprocess.Popen([EXE],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=(3,))
    finally:
        if keep is not None:os.dup2(keep,3);os.close(keep)
        elif fd!=3:os.close(3)
    try:p.stdin.write(data);p.stdin.close()
    except BrokenPipeError:pass
    p.stdin=None;return p
def exact(s,n):
    x=b""
    while len(x)<n:
        q=s.recv(n-len(x));assert q;x+=q
    return x
def main():
    rows=[];cookie=bytes(range(16))
    # Pipe fails at connected descriptor admission before any cookie write.
    r,w=os.pipe()
    try:
        p=launch(r,cookie);assert p.wait(timeout=5)==3 and not p.stdout.read()
    finally:os.close(r);os.close(w)
    rows.append("non-socket descriptor refused")
    for label,response in (
        ("setup refusal",bytes(8)),
        ("wrong X11 protocol",struct.pack("<BBHHH",1,0,12,0,8)),
        ("undersized setup",struct.pack("<BBHHH",1,0,11,0,7)),
        ("wrong pixel byte order",struct.pack("<BBHHH",1,0,11,0,8)+bytes(22)+b"\x01"+bytes(9)),
        ("undersized request limit",struct.pack("<BBHHH",1,0,11,0,8)+bytes(32)),
    ):
        a,b=pair()
        try:
            p=launch(a.fileno(),cookie);a.close()
            req=exact(b,48);assert req[:12]==bytes.fromhex("6c000b000000120010000000") and req[-16:]==cookie
            b.sendall(response);assert p.wait(timeout=5)==3 and not p.stdout.read()
            assert b.recv(1)==b"";rows.append(label)
        finally:a.close();b.close()
    a,b=pair()
    try:
        p=launch(a.fileno(),cookie);a.close();assert exact(b,48)[-16:]==cookie
        b.sendall(b"\x01\0");t=time.monotonic();assert p.wait(timeout=7)==4 and not p.stdout.read()
        assert 2.0<time.monotonic()-t<7;rows.append("partial setup bounded timeout")
    finally:a.close();b.close()
    print(rows);return rows
if __name__=="__main__":Path(sys.argv[1]).write_text(json.dumps(main(),indent=2)+"\n")
