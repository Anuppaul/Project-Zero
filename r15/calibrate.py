"""Measure a 10,000-iteration native empty-scope loop."""
import csv
from pathlib import Path
import struct
import subprocess
import sys
import tempfile

p = Path(__file__).resolve().parent
source = b"".join((p/f).read_bytes() for f in ("clock.z","markers.z","calibration.z"))
with tempfile.TemporaryDirectory() as d:
    exe = Path(d)/"calibration"
    exe.write_bytes(subprocess.check_output([p/"../r11/zero"],input=source))
    exe.chmod(0o700)
    w = csv.writer(sys.stdout, lineterminator="\n")
    w.writerow(["trial","pairs","whole_loop_ns","mean_loop_ns_per_pair","mean_empty_scope_ns"])
    for i in range(1,6):
        v = struct.unpack("<50Q",subprocess.check_output([exe]))
        assert v[32:34] == (1,10000) and 0 < v[17] < v[16] < v[48]
        w.writerow([i,10000,v[16],v[16]/10000,v[17]/10000])
