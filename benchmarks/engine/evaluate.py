"""Trusted evaluator inside the disposable container. No provider access."""
import hashlib
import json
import os
from pathlib import Path
import shlex
import signal
import struct
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, "/opt/pz/tests")
sys.path.insert(0, "/opt/pz/verification")
from cases import terminal_cases
from decode import decode

WORK = Path("/work")
EXE = WORK / "calculator"
FLAGS = ["-std=c17", "-O2", "-Wall", "-Wextra"]


def invoke(args, timeout):
    """Bound diagnostics and kill the command group on deadline."""
    start = time.monotonic()
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(args, cwd=WORK, stdout=out, stderr=err,
                                stdin=subprocess.DEVNULL, start_new_session=True)
        try:
            code = proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            code = -1
        finally:
            # Kill lingering descendants even if the original process exited.
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        out.seek(0)
        err.seek(0)
        stdout = out.read(8193)
        stderr = err.read(4096)
    return code, stdout, stderr, round((time.monotonic() - start) * 1000, 3)


def main(arm):
    result = {"passed": False, "stage": "build", "build_ms": None,
              "test_ms": None, "terminal_passed": 0, "terminal_total": len(terminal_cases()),
              "gui_passed": False, "artifact_bytes": None, "artifact_sha256": None}
    start = time.monotonic()

    def fail(message):
        result["diagnostic"] = str(message)[:3000]
        return result

    try:
        if arm == "source":
            flags = shlex.split(subprocess.check_output(
                ["pkg-config", "--cflags", "--libs", "gtk+-3.0"], text=True))
            code, _, err, _ = invoke(["gcc", *FLAGS, "-x", "c", "/input/artifact", "-x", "none",
                                      *flags, "-o", str(EXE)], 30)
            # Source file has no extension. Force C for precisely that file.
            if code:
                return fail(err.decode(errors="replace"))
        elif arm == "binary":
            with Path("/input/artifact").open(encoding="ascii") as stream:
                data = decode(stream)
            EXE.write_bytes(data)
            EXE.chmod(0o700)
        else:
            raise ValueError("Unknown method")
        result["build_ms"] = round((time.monotonic() - start) * 1000, 3)
        data = EXE.read_bytes()
        if (len(data) < 64 or data[:6] != b"\x7fELF\x02\x01"
                or struct.unpack_from("<HH", data, 16)[0] not in (2, 3)
                or struct.unpack_from("<H", data, 18)[0] != 62):
            return fail("Expected executable x86-64 ELF")
        result["artifact_bytes"] = len(data)
        result["artifact_sha256"] = hashlib.sha256(data).hexdigest()
        result["stage"] = "terminal"
        start = time.monotonic()
        for index, (a, b, expected) in enumerate(terminal_cases(), 1):
            code, stdout, stderr, _ = invoke([str(EXE), a, b], 3)
            if code or stdout != (expected + "\n").encode():
                return fail(f"Terminal case {index}: exit {code}; expected {expected!r}; "
                            f"stdout {stdout[:200]!r}; stderr {stderr[:200]!r}")
            result["terminal_passed"] += 1
        result["stage"] = "gui"
        code, out, err, _ = invoke([
            "xvfb-run", "-a", "dbus-run-session", "--", "env",
            "GTK_MODULES=gail:atk-bridge", "NO_AT_BRIDGE=0", "/usr/bin/python3",
            "/opt/pz/tests/gui.py", str(EXE)], 35)
        if code:
            return fail(f"GUI test exit {code}: {out[-1200:]!r} {err[-1200:]!r}")
        result.update(passed=True, stage="passed", gui_passed=True, diagnostic="")
        return result
    except (OSError, ValueError, UnicodeError, subprocess.SubprocessError) as exc:
        return fail(f"{type(exc).__name__}: {exc}")
    finally:
        field = "build_ms" if result["stage"] == "build" else "test_ms"
        if result[field] is None:
            result[field] = round((time.monotonic() - start) * 1000, 3)


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1]), ensure_ascii=True))
