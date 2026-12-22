"""Copy offset-addressed literal hex to a new, non-executable file."""
import argparse
from pathlib import Path


def decode(lines):
    image = bytearray()
    for number, line in enumerate(lines, 1):
        offset, separator, payload = line.partition(":")
        if not separator or not offset or any(c not in "0123456789abcdefABCDEF" for c in offset):
            raise ValueError(f"Invalid offset on line {number}")
        start = int(offset, 16)
        chunk = bytes.fromhex(payload)
        if not chunk or start < len(image) or start + len(chunk) > 16 * 1024 * 1024:
            raise ValueError(f"Empty, overlapping or oversized record on line {number}")
        image.extend(bytes(start - len(image)))
        image.extend(chunk)
    if not image:
        raise ValueError("Missing byte image")
    return image


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with args.source.open(encoding="ascii") as source:
        data = decode(source)
    with args.destination.open("xb") as output:
        output.write(data)
