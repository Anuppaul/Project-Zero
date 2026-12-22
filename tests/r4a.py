"""R4-A regression tests. Prepare token data before running this file."""
import base64
import csv
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/r4a"))
import count


def block_network(event, args):
    if event in ("socket.connect", "socket.getaddrinfo"):
        raise AssertionError(f"Unexpected network operation: {event}")


class OfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sys.addaudithook(block_network)
        cls.data = count.representations(ROOT)

    def test_reversible_formats(self):
        image = (ROOT / "pz002/calculator").read_bytes()
        self.assertEqual(len(image), 6144)
        self.assertEqual(bytes.fromhex(self.data["flat_hex"].decode()), image)
        self.assertEqual(base64.b64decode(self.data["base64"], validate=True), image)
        bits = self.data["bits"]
        self.assertEqual(len(bits), 8 * len(image))
        self.assertEqual(int(bits, 2).to_bytes(len(image), "big"), image)

    def test_changed_image_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "pz002").mkdir()
            (root / "pz002/calculator").write_bytes(b"X")
            (root / "pz002/calculator.hex").write_bytes(b"0000: 59\n")
            with self.assertRaisesRegex(ValueError, "does not reproduce"):
                count.representations(root)

    def test_offline_snapshot_and_totals(self):
        report = count.measure(self.data, count.offline_encodings())
        self.assertEqual(report, (count.HERE / "results.csv").read_bytes())
        rows = list(csv.DictReader(report.decode().splitlines()))
        self.assertEqual(len(rows), 14)
        for name in count.ENCODINGS:
            group = {r["representation"]: r for r in rows if r["encoding"] == name}
            total = sum(int(group[k]["tokens"]) for k in ("c_source", "c_header"))
            self.assertEqual(int(group["c_total"]["tokens"]), total)
            for key in ("editable_hex", "flat_hex", "base64", "bits"):
                diff = int(group[key]["tokens"]) - total
                self.assertEqual(int(group[key]["delta_vs_c_total"]), diff)
                self.assertEqual(group[key]["pct_vs_c_total"], f"{100*diff/total:.2f}")

    def test_empty_cache_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            proc = subprocess.run([sys.executable, str(count.HERE / "count.py")],
                                  env=dict(os.environ, TIKTOKEN_CACHE_DIR=tmp),
                                  capture_output=True, timeout=30)
            self.assertNotEqual(proc.returncode, 0)
            self.assertIn(b"Missing tokenizer data", proc.stderr)
            self.assertEqual(proc.stdout, b"")
            self.assertFalse(list(Path(tmp).iterdir()))


if __name__ == "__main__":
    unittest.main()
