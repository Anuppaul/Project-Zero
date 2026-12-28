"""Create temporary measured copy of frozen wire-client, never edit it."""
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent.parent
source=(ROOT/'r28r/wire-client.mjs').read_text()
def once(old,new):
    global source
    if source.count(old)!=1:raise ValueError("instrumentation anchor mismatch")
    source=source.replace(old,new,1)
once("const child=spawn(python,", """const measurements=[await idle(python)];
const child=spawn(python,""")
once("send('notifications/initialized',{},true);","measurements.push(capture(child,python,'initialized_server'));\n send('notifications/initialized',{},true);")
once("check('output clean',noFiles());","check('output clean',noFiles());\n measurements.push(capture(child,python,'after_workload_before_shutdown'));")
once("stderrBytes,results},null,2)","stderrBytes,results,measurements},null,2)")
source="import {capture,idle} from '../r28bx/sample.mjs';\n"+source
Path(sys.argv[1]).write_text(source)
