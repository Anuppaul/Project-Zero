"""Check the exact byte image before running the terminal acceptance cases."""
from cases import terminal_cases
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
exe = root / "pz001/calculator"
image = bytearray()
for line in exe.with_suffix(".hex").read_text().splitlines():
    offset, payload = line.split(":")
    start = int(offset, 16)
    if not len(image) <= start < 2560:
        raise ValueError(line)
    image.extend(bytes(start - len(image)))
    image.extend(bytes.fromhex(payload))
if len(image) != 2560 or image != exe.read_bytes():
    raise SystemExit("Byte image mismatch")
subprocess.run(["sha256sum", "-c", "SHA256SUMS"], cwd=root, check=True)
cases = terminal_cases()
for a, b, expected in cases:
    output = subprocess.check_output([exe, a, b], text=True, timeout=5)
    if output != expected + "\n":
        raise SystemExit(f"{a!r} + {b!r}: {output!r} expected {expected!r}")
print(f"Byte match and {len(cases)} terminal cases passed")
