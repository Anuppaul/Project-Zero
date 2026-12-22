"""Provider and isolated evaluator adapters."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]


def ms(start):
    return round((time.monotonic() - start) * 1000, 3)


def provider(request, timeout):
    start = time.monotonic()
    try:
        proc = subprocess.run([sys.executable, str(Path(__file__).with_name("provider.py"))],
                              input=json.dumps(request), text=True, capture_output=True,
                              timeout=timeout, check=False)
        if proc.returncode != 0:
            return None, ms(start), proc.stderr[-1200:].strip()
        return json.loads(proc.stdout), ms(start), None
    except subprocess.TimeoutExpired:
        return None, ms(start), "Provider deadline exceeded; usage unknown"
    except (ValueError, OSError) as exc:
        return None, ms(start), f"Provider error: {type(exc).__name__}"


def image_id(image):
    if sys.platform != "linux":
        raise RuntimeError("Run the benchmark on a Linux x86-64 disposable VM")
    data = json.loads(subprocess.check_output(["docker", "image", "inspect", image],
                                             timeout=15, text=True))[0]
    if data["Architecture"] != "amd64" or data["Os"] != "linux":
        raise ValueError("Evaluator image must be Linux amd64")
    return data["Id"]


def evaluator(image, arm, artifact, timeout):
    """Only the candidate is mounted. No network, API key or host workspace."""
    name = "pz-trial-" + uuid.uuid4().hex
    start = time.monotonic()
    # Copy into a readable temp directory, including on a rootless Docker daemon.
    with tempfile.TemporaryDirectory(prefix="pz-input-") as folder:
        path = Path(folder)
        path.chmod(0o755)
        candidate = path / "artifact"
        candidate.write_bytes(artifact.encode("utf-8"))
        candidate.chmod(0o444)
        command = ["docker", "run", "--rm", "--name", name, "--network", "none",
                   "--read-only", "--user", "10001:10001", "--cap-drop", "ALL",
                   "--security-opt", "no-new-privileges", "--pids-limit", "128",
                   "--memory", "512m", "--memory-swap", "512m", "--cpus", "1",
                   "--ulimit", "fsize=16777216:16777216", "--ulimit", "core=0:0",
                   "--log-driver", "none", "--tmpfs", "/tmp:rw,nosuid,nodev,mode=1777,size=64m",
                   "--tmpfs", "/work:rw,nosuid,nodev,exec,mode=1777,size=64m",
                   "--mount", f"type=bind,src={candidate},dst=/input/artifact,readonly",
                   image, arm]
        try:
            proc = subprocess.run(command, text=True, capture_output=True, timeout=timeout)
            if proc.returncode in (125, 126, 127):
                return {"infrastructure_error": "Docker startup failed: " + proc.stderr[-1000:],
                        "elapsed_ms": ms(start)}
            if proc.returncode:
                return {"passed": False, "stage": "sandbox", "diagnostic":
                        f"Evaluator exited {proc.returncode}: {proc.stderr[-1000:]}",
                        "elapsed_ms": ms(start)}
            result = json.loads(proc.stdout)
            if not isinstance(result, dict) or type(result.get("passed")) is not bool:
                raise ValueError("Invalid evaluator result")
            result["elapsed_ms"] = ms(start)
            return result
        except subprocess.TimeoutExpired:
            return {"passed": False, "stage": "deadline", "diagnostic": "Validation deadline exceeded",
                    "elapsed_ms": ms(start)}
        except (OSError, ValueError) as exc:
            return {"infrastructure_error": f"Evaluator error: {type(exc).__name__}",
                    "elapsed_ms": ms(start)}
        finally:
            try:
                subprocess.run(["docker", "rm", "-f", name], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL, timeout=10, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
