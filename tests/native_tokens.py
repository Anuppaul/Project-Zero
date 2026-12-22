"""Native PZN1 round trips, minimum segmentation, and failure modes."""
from itertools import product
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/native"))
import tokenizer as t


class NativeTests(unittest.TestCase):
    def test_round_trip(self):
        rng = random.Random(42)
        examples = [b"", b"x", bytes(range(256)), bytes(259), b"abc" * 180,
                    b"\x00A\x00" * 100, rng.randbytes(515), rng.randbytes(4097)]
        for profile in t.VOCABS:
            for data in examples:
                with self.subTest(profile=profile, size=len(data)):
                    self.assertEqual(t.decode(t.encode(data, profile), profile), data)
                    self.assertEqual(t.deserialize(t.serialize(data, profile)), data)

    def test_boundaries(self):
        self.assertEqual(t.decode([0, 255, t.PAIR, t.ZERO-1]), b"\0\xff\0\0\xff\xff")
        self.assertEqual(t.decode([t.ZERO, t.COPY-1]), bytes(261))
        self.assertEqual(t.decode([65, t.COPY], "copy"), b"A"*5)
        prefix = bytes(range(256))*16
        self.assertEqual(t.decode([*prefix, t.LIMIT-1], "copy"), prefix+prefix[:35])

    def test_optimum_against_independent_forward_search(self):
        for n in range(10):
            for values in product((0, 1), repeat=n):
                raw = bytes(values)
                best = [0] + [n+1]*n
                for i in range(n):
                    for j in range(i+1, n+1):
                        piece = raw[i:j]
                        if len(piece) <= 2 or not any(piece) or (
                                len(piece) >= 4 and piece in raw[:j-1]):
                            best[j] = min(best[j], best[i]+1)
                self.assertEqual(len(t.encode(raw, "copy")), best[n], raw)

    def test_invalid_ids(self):
        for ids in ([-1], [t.LIMIT], [True], [0.5], [t.COPY], [1, t.COPY+1]):
            with self.assertRaises(ValueError):
                t.decode(ids, "copy")
        with self.assertRaises(ValueError):
            t.decode([0, t.COPY], "static")

    def test_corrupt_stream(self):
        blob = t.serialize(b"ab")
        for bad in (blob[:10], b"!" + blob[1:], blob[:-1], blob+b"!",
                    blob[:-1]+b"\x01", blob[:-3]+bytes(3),
                    blob[:16]+bytes(32)+blob[48:]):
            with self.assertRaises(ValueError):
                t.deserialize(bad)
        with self.assertRaises(ValueError):
            t.deserialize(blob, max_bytes=1)

    def test_target_on_original_elf(self):
        image = (ROOT / "pz002/calculator").read_bytes()
        for profile, expected in (("static", 1761), ("copy", 1248)):
            ids = t.encode(image, profile)
            self.assertEqual(len(ids), expected)
            self.assertLess(len(ids), 1949)
            self.assertEqual(t.decode(ids, profile), image)


if __name__ == "__main__":
    unittest.main()
