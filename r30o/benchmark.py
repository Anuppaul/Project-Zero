"""External process-launch benchmark of two frozen R30-N native consumers."""
import argparse
import hashlib
import json
import pathlib
import platform
import statistics
import struct
import subprocess
import time

PINS = {
    'square-pool': 'a4cb170c88ec93b4c95430f9036ef5db5b54d7495eadeef26d20d776595caaec',
    'media-io': '7f37927cec18601630cfecef2574de1adb3ecb76ed2b33207b30d74c31348a80',
}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('examples', type=pathlib.Path)
    a = p.parse_args()
    root = a.examples.resolve(strict=True)
    if platform.machine() != 'x86_64' or platform.system() != 'Linux':
        raise SystemExit('Linux x86-64 required')
    packets = {
        'square-pool': struct.pack('<II256I', 256, 0, *range(256)),
        'media-io': struct.pack('<III', 267, 0, 0) + bytes(262144),
    }
    out = {}
    for name, digest in PINS.items():
        binary = root / name
        raw = binary.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError('native fixture mismatch: ' + name)
        times = []
        for i in range(31):
            t = time.perf_counter_ns()
            r = subprocess.run([binary], input=packets[name],
                               capture_output=True, timeout=5)
            elapsed = (time.perf_counter_ns() - t) / 1e6
            if r.returncode or r.stderr:
                raise RuntimeError(f'{name}: exit {r.returncode}, unexpected stderr')
            if name == 'square-pool':
                n1, n2, pid1, pid2, *squares = struct.unpack('<4I256Q', r.stdout)
                if not (n1 and n2 and n1+n2 == 256 and pid1 and pid2 and
                        pid1 != pid2 and squares == [k*k for k in range(256)]):
                    raise ValueError('incorrect worker output')
            elif r.stdout != bytes(196608):
                raise ValueError('incorrect media output')
            if i:
                times.append(elapsed)
        bad = subprocess.run([binary], input=b'', capture_output=True, timeout=5)
        if bad.returncode != 1 or bad.stdout or bad.stderr:
            raise ValueError('empty-input refusal failed: ' + name)
        out[name] = {
            'sha256': digest, 'bytes': len(raw), 'runs': len(times),
            'median_ms': round(statistics.median(times), 3),
            'p95_ms': round(sorted(times)[28], 3),
            'min_ms': round(min(times), 3),
            'max_ms': round(max(times), 3),
            'empty_input_refused': True,
        }
    print(json.dumps({'scope': 'wall clock including launch and pipe I/O; one warmup discarded',
                      'machine': platform.machine(), 'results': out}, indent=2))

if __name__ == '__main__':
    main()
