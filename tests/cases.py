"""Shared deterministic PZ-001 terminal acceptance cases."""
import random

def terminal_cases():
    rng = random.Random(1)
    pairs = [("0", "0"), ("25", "15"), ("000000007", "00003"),
             ("999999999", "999999999"), ("1", "999999999")]
    pairs.extend((str(rng.randrange(10**9)), str(rng.randrange(10**9))) for _ in range(100))
    cases = [(a, b, f"Result: {int(a)+int(b)}") for a, b in pairs]
    for invalid in ("", " ", "1 ", " 1", "1.5", "-1", "+2", "1a", "৯", "0000000000", "9"*4096):
        for a, b in [(invalid, "1"), ("1", invalid)]:
            cases.append((a, b, "Enter 1-9 digits in each field."))
    return cases
