"""Check the exact byte image before running the terminal acceptance cases."""
import random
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
rng = random.Random(1)
pairs = [("0", "0"), ("25", "15"), ("000000007", "00003"),
         ("999999999", "999999999"), ("1", "999999999")]
pairs.extend((str(rng.randrange(10**9)), str(rng.randrange(10**9))) for _ in range(100))
cases = [(a, b, f"Result: {int(a)+int(b)}") for a, b in pairs]
for invalid in ("", " ", "1 ", " 1", "1.5", "-1", "+2", "1a", "৯", "0000000000", "9"*4096):
    for a, b in [(invalid, "1"), ("1", invalid)]:
        cases.append((a, b, "Enter 1-9 digits in each field."))
for a, b, expected in cases:
    output = subprocess.check_output([exe, a, b], text=True, timeout=5)
    if output != expected + "\n":
        raise SystemExit(f"{a!r} + {b!r}: {output!r} expected {expected!r}")
print(f"Byte match and {len(cases)} terminal cases passed")
