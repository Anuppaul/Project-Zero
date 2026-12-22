"""Replay the same keys dispatched by the native PZ-002 window."""
from pathlib import Path
import random
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
exe = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else root / "pz002/calculator"
timeout = int(sys.argv[2]) if len(sys.argv) > 2 else 3
overflow = "999999999999*" * 25 + "999999999999="
cases = {
    "": "0", "25+15=": "40", "4-9=": "-5", "12*9=": "108",
    "7/2=": "3.5", "0/3=": "0", "1/3=": "0.333333333333",
    "9/0=": "Cannot divide by 0", "4/0=+B": "Cannot divide by 0",
    "4/0=2+3=": "5", "1/0=C": "0", "1.2.3": "1.23",
    ".5+.25=": "0.75", "0.3-0.2-0.1=": "0", "5+*4=": "20",
    "4+5*2=": "18", "10-15=*2=": "-10", "5N*3N=": "15",
    "9+N2=": "7", "5NN": "5", "50%": "0.5", "200*15%=": "30",
    "123B": "12", "1NB": "0", "3+6C2=": "2", "0007": "7",
    "1234567890123456": "123456789012345", "5+3=4": "4",
    overflow: "Overflow", overflow + "2+7=": "9",
}
rng = random.Random(2)
for _ in range(100):
    a, b = rng.randrange(100000), rng.randrange(1, 10000)
    for op, value in zip("+-*/", (a+b, a-b, a*b, a/b)):
        cases[f"{a}{op}{b}="] = format(value, ".12g")
for keys, expected in cases.items():
    result = subprocess.check_output([exe, keys], text=True, timeout=timeout)
    if result != expected + "\n":
        raise SystemExit(f"{keys!r} gave {result!r}, expected {expected!r}")
print(f"{len(cases)} PZ-002 keypad sequences passed")
