"""Run both accessible DBES bundle selectors on the actual desktop AT-SPI bus."""
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory, TemporaryFile

ROOT = Path(__file__).resolve().parent.parent
HERE = Path(__file__).resolve().parent
from layout import build, strict_producer

sys.path.insert(0, str(ROOT / 'r28cu'))
from test_target import Atspi, named, wait

ROWS = b'000001,000000,000000\n000001,010001,000001\n000000,000000,000000\n'
EXPECTED = {
    'summary': {'rows': 3, 'first': [1, 0, 0], 'last': [0, 0, 0], 'min': [0, 0, 0], 'max': [1, 10001, 1]},
    'profile': {'bytes': 63, 'rows': 3, 'fields': 9, 'empty_fields': 0, 'quoted_fields': 0,
                'min_columns': 3, 'max_columns': 3, 'ragged_rows': 0},
}


def exercise(root, directory, mode, producer):
    file = directory / f'{mode}.bundle'
    args = [sys.executable, '-I', '-B', str(HERE / 'dbes-launch.py'), mode,
            '--output-dir', str(directory), '--seconds', '30']
    with TemporaryFile() as log, subprocess.Popen(args, stdout=subprocess.PIPE, stderr=log) as child:
        try:
            def find_frame():
                assert child.poll() is None, f'{mode} launcher exited early'
                app = named(root, 'Project Zero Inventory Tally')
                return named(app, 'Inventory Tally') if app else None

            frame = wait(find_frame)
            def action(button, index=0):
                assert wait(lambda: named(frame, button)).do_action(index), button

            action('Increase Received')
            wait(lambda: named(frame, 'Received: 1'))
            action('Export CSV')
            wait(lambda: named(frame, 'Exported CSV row.'))
            action('Increase Packed')
            action('Increase Packed', 1)
            action('Increase Rejected')
            wait(lambda: named(frame, 'Packed: 10001') and named(frame, 'Rejected: 1'))
            action('Export CSV')
            wait(lambda: named(frame, 'Exported CSV row.'))
            action('Reset all')
            wait(lambda: all(named(frame, f'{name}: 0') for name in ('Received', 'Packed', 'Rejected')))
            action('Export CSV')
            wait(lambda: named(frame, 'Exported CSV row.'))
            action('Close')
            stdout, _ = child.communicate(timeout=10)
            assert child.returncode == 0
            assert json.loads(stdout) == EXPECTED[mode]
            wait(lambda: named(root, 'Project Zero Inventory Tally') is None)
        except BaseException:
            log.seek(0)
            sys.stderr.write(log.read().decode(errors='replace'))
            raise
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
    data = file.read_bytes()
    magic, version, selector, receipt_length, csv_length, proof_length, reserved = struct.unpack_from('<8s6I', data)
    assert (magic, version, selector, proof_length, reserved) == (b'PZWSES01', 1, mode == 'profile', 128, 0)
    assert data[64:96] == hashlib.sha256(producer).digest()
    assert csv_length == len(ROWS) and data[32+receipt_length:-128] == ROWS
    assert len(data) == 32 + receipt_length + csv_length + proof_length
    assert file.stat().st_mode & 0o777 == 0o600
    duplicate = subprocess.run(args, capture_output=True, timeout=10)
    assert duplicate.returncode == 7 and not duplicate.stdout, (duplicate.returncode, duplicate.stdout, duplicate.stderr)
    assert file.read_bytes() == data
    assert named(root, 'Project Zero Inventory Tally') is None
    old = subprocess.run([ROOT/'r28ai/fixtures/bundle-inspect.elf'], input=data, capture_output=True, timeout=5)
    assert old.returncode == 1 and not old.stdout
    print(f'{mode}: AT-SPI actions, exact native report/rows, accessible producer pin and no-replace verified')


def main():
    Atspi.init()
    Atspi.set_timeout(1000, 1000)
    root = Atspi.get_desktop(0)
    assert named(root, 'Project Zero Inventory Tally') is None, 'Close the existing accessible window first'
    for name, binary in build().items():
        assert (HERE/name).read_bytes() == binary, name
    producer = strict_producer()
    with TemporaryDirectory() as directory:
        for mode in EXPECTED:
            exercise(root, Path(directory), mode, producer)


if __name__ == '__main__':
    main()
