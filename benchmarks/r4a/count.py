"""R4-A. Count stored calculator representations without model calls."""
import argparse
import base64
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys
from unittest.mock import patch

import tiktoken
import tiktoken.load

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from verification.decode import decode

ENCODINGS = ("o200k_base", "cl100k_base")


def offline_encodings():
    # The pinned tiktoken loader checks each cached BPE against its SHA-256.
    # Disallow its download fallback, even on a missing or corrupt cache.
    error = RuntimeError("Missing tokenizer data. Run count.py --prepare once online.")
    with patch.object(tiktoken.load, "read_file", side_effect=error):
        return [tiktoken.get_encoding(name) for name in ENCODINGS]


def representations(root):
    image = (root / "pz002/calculator").read_bytes()
    editable = (root / "pz002/calculator.hex").read_bytes()
    if not image or decode(editable.decode("ascii").splitlines()) != image:
        raise ValueError("PZ-002 editable hex does not reproduce the executable")
    c_dir = root / "benchmarks/pz002-size"
    source = (c_dir / "calculator.c").read_bytes()
    header = (c_dir / "runtime.h").read_bytes()
    if not source or not header:
        raise ValueError("Missing C implementation or runtime declarations")
    return {
        "c_source": source,
        "c_header": header,
        "editable_hex": editable,
        "flat_hex": image.hex().encode("ascii"),
        "base64": base64.b64encode(image),
        "bits": "".join(f"{byte:08b}" for byte in image).encode("ascii"),
    }


def measure(data, encodings):
    output = io.StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["encoding", "representation", "bytes", "tokens",
                     "delta_vs_c_total", "pct_vs_c_total", "sha256"])
    for enc in encodings:
        counts = {}
        for key, raw in data.items():
            ids = enc.encode_ordinary(raw.decode("utf-8"))
            if enc.decode_bytes(ids) != raw:
                raise ValueError(f"Lossy tokenization for {key}")
            counts[key] = len(ids)
        baseline = counts["c_source"] + counts["c_header"]
        for key in ("c_source", "c_header", "c_total", "editable_hex", "flat_hex",
                    "base64", "bits"):
            if key == "c_total":
                size = len(data["c_source"]) + len(data["c_header"])
                tokens, digest = baseline, ""
            else:
                size, tokens = len(data[key]), counts[key]
                digest = sha256(data[key]).hexdigest()
            diff = tokens - baseline
            delta = ("", "") if key in ("c_source", "c_header") else (
                diff, f"{100 * diff / baseline:.2f}")
            writer.writerow([enc.name, key, size, tokens, *delta, digest])
    return output.getvalue().encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true", help="cache both public vocabularies online")
    mode.add_argument("--check", action="store_true", help="compare with the frozen CSV offline")
    args = parser.parse_args()
    if tiktoken.__version__ != "0.14.0":
        parser.error("Install benchmarks/r4a/requirements.txt")
    if args.prepare:
        for name in ENCODINGS:
            tiktoken.get_encoding(name)
            print(f"Ready: {name}")
        return
    try:
        report = measure(representations(ROOT), offline_encodings())
    except (OSError, RuntimeError, ValueError) as exc:
        parser.error(str(exc))
    if args.check:
        if report != (HERE / "results.csv").read_bytes():
            raise SystemExit("R4-A mismatch. Review inputs and tokenizer before updating the snapshot.")
        print("R4-A offline counts and representation hashes match results.csv")
    else:
        sys.stdout.buffer.write(report)


if __name__ == "__main__":
    main()
