"""PZN1: lossless, training-free byte tokens. No executable loading or execution."""
import argparse
import hashlib
from pathlib import Path
import struct

PAIR, ZERO, COPY = 256, 65792, 66048
WINDOW = 4096
LIMIT = COPY + WINDOW * 32
VOCABS = {"byte": PAIR, "pair": ZERO, "static": COPY, "copy": LIMIT}
HEADER = struct.Struct(">4sIII32s")


def encode(data: bytes, profile="static"):
    """Minimum token count by suffix DP. Ties prefer longer then nearer matches."""
    vocab = VOCABS[profile]
    n = len(data)
    if vocab == PAIR:
        return list(data)
    cost = [0] * (n + 1)
    choice = [None] * n
    zeros = 0
    for i in range(n - 1, -1, -1):
        zeros = min(258, zeros + 1) if data[i] == 0 else 0
        best = (cost[i + 1], -1, data[i])
        if i + 1 < n:
            best = min(best, (cost[i + 2], -2, PAIR + 256 * data[i] + data[i + 1]))
        if vocab >= COPY:
            for length in range(3, zeros + 1):
                best = min(best, (cost[i + length], -length, ZERO + length - 3))
        if vocab == LIMIT and i and zeros < 35:
            # The search ends at i+length-1 (exclusive), so a match starts
            # strictly before i. Overlap repeats a prefix as in LZ decoding.
            for length in range(max(4, zeros + 1), min(35, n - i) + 1):
                pos = data.rfind(data[i:i + length], max(0, i - WINDOW), i + length - 1)
                if pos < 0:
                    break
                token = COPY + (length - 4) * WINDOW + (i - pos - 1)
                best = min(best, (cost[i + length], -length, token))
        cost[i] = best[0] + 1
        choice[i] = -best[1], best[2]
    ids = []
    i = 0
    while i < n:
        length, token = choice[i]
        ids.append(token)
        i += length
    return ids


def decode(ids, profile="static", *, max_bytes=None):
    vocab = VOCABS[profile]
    out = bytearray()
    for token in ids:
        if type(token) is not int or not 0 <= token < vocab:
            raise ValueError("Invalid token ID for profile")
        if token < PAIR:
            out.append(token)
        elif token < ZERO:
            out.extend((token - PAIR).to_bytes(2, "big"))
        elif token < COPY:
            out.extend(bytes(token - ZERO + 3))
        else:
            length, distance = divmod(token - COPY, WINDOW)
            distance += 1
            if distance > len(out):
                raise ValueError("Copy precedes start of output")
            for _ in range(length + 4):
                out.append(out[-distance])
        if max_bytes is not None and len(out) > max_bytes:
            raise ValueError("Decoded data exceeds output limit")
    return bytes(out)


def _pack(ids, width):
    pending = bits = 0
    out = bytearray()
    for token in ids:
        pending = (pending << width) | token
        bits += width
        while bits >= 8:
            bits -= 8
            out.append(pending >> bits)
            pending &= (1 << bits) - 1
    if bits:
        out.append(pending << (8 - bits))
    return bytes(out)


def _unpack(payload, width):
    pending = bits = 0
    for value in payload:
        pending = (pending << 8) | value
        bits += 8
        if bits >= width:
            bits -= width
            yield pending >> bits
            pending &= (1 << bits) - 1
    if pending:
        raise ValueError("Nonzero padding")


def serialize(data, profile="static"):
    ids = encode(data, profile)
    vocab = VOCABS[profile]
    return HEADER.pack(b"PZN1", vocab, len(data), len(ids), hashlib.sha256(data).digest()) + _pack(
        ids, (vocab - 1).bit_length())


def deserialize(blob, *, max_bytes=64 * 1024 * 1024):
    if len(blob) < HEADER.size:
        raise ValueError("Truncated header")
    magic, vocab, size, count, digest = HEADER.unpack_from(blob)
    if magic != b"PZN1" or vocab not in VOCABS.values():
        raise ValueError("Unknown format or vocabulary")
    profile = next(k for k, v in VOCABS.items() if v == vocab)
    width = (vocab - 1).bit_length()
    if size > max_bytes or count > size or len(blob) != HEADER.size + (count * width + 7) // 8:
        raise ValueError("Invalid stream length or output limit")
    data = decode(_unpack(blob[HEADER.size:], width), profile, max_bytes=size)
    if len(data) != size or hashlib.sha256(data).digest() != digest:
        raise ValueError("Decoded length or digest mismatch")
    return data


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="operation", required=True)
    for op in ("encode", "decode", "count"):
        cmd = sub.add_parser(op)
        cmd.add_argument("source", type=Path)
        if op != "count":
            cmd.add_argument("destination", type=Path)
        if op != "decode":
            cmd.add_argument("--profile", choices=VOCABS, default="static")
    args = cli.parse_args()
    try:
        raw = args.source.read_bytes()
        if args.operation == "count":
            print(len(encode(raw, args.profile)))
            return
        out = serialize(raw, args.profile) if args.operation == "encode" else deserialize(raw)
        with args.destination.open("xb") as dest:
            dest.write(out)
    except (OSError, ValueError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
