"""Container entry point. Validate a single Ollama response without repairing it."""
import json
import shlex
import subprocess
import sys
import time

from evaluate_base import EXE, invoke
from decode import decode


def evaluate(arm):
    result = {"passed": False, "stage": "build"}
    start = time.monotonic()
    try:
        if arm == "source":
            flags = shlex.split(subprocess.check_output(
                ["pkg-config", "--cflags", "--libs", "gtk+-3.0"], text=True))
            rc, _, err, _ = invoke(["gcc", "-std=c17", "-O2", "-x", "c", "/input/artifact",
                                     "-x", "none", *flags, "-o", str(EXE)], 30)
            if rc:
                raise ValueError(err[:800].decode(errors="replace"))
        elif arm == "binary":
            with open("/input/artifact", encoding="ascii") as stream:
                image = decode(stream)
            if image[:6] != b"\x7fELF\x02\x01" or image[18:20] != b"\x3e\x00":
                raise ValueError("Expected x86-64 ELF")
            EXE.write_bytes(image)
            EXE.chmod(0o700)
        else:
            raise ValueError("Unknown arm")
        result["build_s"] = round(time.monotonic()-start, 4)
        result["bytes"] = EXE.stat().st_size
        for stage, prefix, script, seconds in [
            ("terminal", [], "pz002.py", 100),
            ("gui", ["xvfb-run", "-a", "dbus-run-session", "--", "env", "NO_AT_BRIDGE=0",
                     "GTK_MODULES=gail:atk-bridge"], "pz002_gui.py", 35),
        ]:
            result["stage"] = stage
            rc, out, err, _ = invoke(prefix + ["/usr/bin/python3", "/opt/pz/tests/"+script,
                                              str(EXE)], seconds)
            if rc:
                raise ValueError((out+err)[-800:].decode(errors="replace"))
        result.update(stage="passed", passed=True)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result["diagnostic"] = str(exc)[:800]
    return result


if __name__ == "__main__":
    print(json.dumps(evaluate(sys.argv[1])))
