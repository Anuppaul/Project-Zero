"""Transport for the literal 311-byte native Linux clock reader."""
import os,struct,subprocess as sp,time
from pathlib import Path
CLOCK=Path(__file__).resolve().parent/"clock"

def stamp(pid):
    raw=sp.check_output([CLOCK],input=struct.pack("<I",pid),timeout=3)
    cs,cn,ws,wn=struct.unpack("<4Q",raw)
    return cs*10**9+cn,ws*10**9+wn

if __name__=="__main__":
    assert CLOCK.read_bytes()==bytes.fromhex(CLOCK.with_suffix(".hex").read_text())
    for data,expected in [(b"",1),(b"\x00"*4,2),(struct.pack("<I",2147483647),2)]:
        p=sp.run([CLOCK],input=data,capture_output=True)
        assert p.returncode==expected and not p.stdout
    for _ in range(10):
        c0=time.process_time_ns()
        t0=time.monotonic_ns()
        c,t=stamp(os.getpid())
        assert c0<=c<=time.process_time_ns() and t0<=t<=time.monotonic_ns()
    print("Clock byte match, 3 malformed inputs and 10 CPU/wall timestamp bounds PASS")
