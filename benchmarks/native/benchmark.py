"""Compare the PZ-002 ELF and both C files under identical native profiles."""
import argparse
import base64
import csv
from hashlib import sha256
import io
from pathlib import Path
import sys

import tokenizer as codec

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
R4A = HERE.parent / "r4a"


def inputs():
    files = {"pz002": ROOT / "pz002/calculator",
             "c_source": HERE.parent / "pz002-size/calculator.c",
             "c_header": HERE.parent / "pz002-size/runtime.h"}
    data = {name: path.read_bytes() for name, path in files.items()}
    with (R4A / "results.csv").open(encoding="ascii") as f:
        refs = {r["representation"]: r for r in csv.DictReader(f) if r["encoding"] == "o200k_base"}
    sys.path.insert(0, str(ROOT))
    from verification.decode import decode
    editable = (ROOT / "pz002/calculator.hex").read_bytes()
    if decode(editable.decode("ascii").splitlines()) != data["pz002"]:
        raise ValueError("ELF differs from the editable image")
    for name, raw in (("editable_hex", editable), ("c_source", data["c_source"]),
                      ("c_header", data["c_header"])):
        if sha256(raw).hexdigest() != refs[name]["sha256"]:
            raise ValueError(f"{name} differs from the R4-A baseline")
    return data, int(refs["c_total"]["tokens"]), int(refs["editable_hex"]["tokens"])


def report(text=False):
    data, target, original = inputs()
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    if text:
        sys.path.insert(0, str(R4A))
        from count import offline_encodings
        encodings = offline_encodings()
        writer.writerow(["profile", "input", "base64_chars", *[e.name for e in encodings]])
    else:
        writer.writerow(["profile", "vocab", "bits_per_id", "elf_ids", "c_source_ids",
                         "c_header_ids", "c_total_ids", "elf_pct_below_native_c",
                         "elf_packed_bytes", "c_packed_bytes", "r4a_hex", "r4a_c",
                         "below_r4a_c", "elf_packed_sha256", "elf_restored_sha256"])
    for profile, vocab in codec.VOCABS.items():
        streams = {k: codec.serialize(v, profile) for k, v in data.items()}
        for name, stream in streams.items():
            if codec.deserialize(stream) != data[name]:
                raise ValueError(f"Round trip failed for {profile}/{name}")
            if text:
                value = base64.b64encode(stream).decode("ascii")
                writer.writerow([profile, name, len(value),
                                 *[len(e.encode_ordinary(value)) for e in encodings]])
        if text:
            continue
        counts = {k: codec.HEADER.unpack_from(v)[3] for k, v in streams.items()}
        elf = counts["pz002"]
        total = counts["c_source"] + counts["c_header"]
        writer.writerow([profile, vocab, (vocab - 1).bit_length(), elf, counts["c_source"],
                         counts["c_header"], total, f"{100*(total-elf)/total:.2f}",
                         len(streams["pz002"]), len(streams["c_source"]) + len(streams["c_header"]),
                         original, target, elf < target, sha256(streams["pz002"]).hexdigest(),
                         sha256(codec.deserialize(streams["pz002"])).hexdigest()])
    return out.getvalue().encode("ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify the tracked CSV")
    parser.add_argument("--text", action="store_true", help="count Base64 via cached R4-A encodings")
    args = parser.parse_args()
    result = report(args.text)
    if args.check:
        path = HERE / ("transport.csv" if args.text else "results.csv")
        if path.read_bytes() != result:
            raise SystemExit(f"Snapshot mismatch: {path.name}")
        print(f"Matched {path.name} and restored every input byte for all four profiles")
    else:
        sys.stdout.buffer.write(result)
