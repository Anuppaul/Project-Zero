"""Launch the accessible Inventory Tally in the DBES desktop workflow."""
import argparse
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'r28cu'))
import bridge

PINS = {
    'accessible-bundle-publisher': ('r28cv/accessible-bundle-publisher.elf', 26821,
                                   '73a53eb944bc0f4a41f100b7b0d26bfa76ced6f7f58e28ed6c64d4cf996fa353'),
    'accessible-bundle-inspect': ('r28cv/accessible-bundle-inspect.elf', 5317,
                                 '4258ddcfcf250c757908992d89da7d298c03067903b164d6cf51a541a8863e81'),
}


def launch_bundle(mode, directory, name, seconds):
    native = bridge.owner.load_frozen()
    native.cookie_from_output = bridge.owner.cookie_from_selected_output
    native.PINS.update(PINS)
    fd = native.privdir(directory)
    try:
        status = bridge.run_native(native, 'accessible-bundle-publisher', (mode, str(seconds), name), fd)
        if status:
            print(f'DBES accessible publisher exited with status {status}', file=sys.stderr)
            return status
        bundle, _ = native.read(fd, name, 66320)
        with native.pinned(('accessible-bundle-inspect',)) as images:
            status, proof = native.native(images['accessible-bundle-inspect'], [], {}, input=bundle)
        if status or len(proof) != 128:
            print('DBES accessible bundle did not pass native inspection', file=sys.stderr)
            return 1
        selection, length, _csv_length = struct.unpack_from('<III', bundle, 12)
        if selection != int(mode == 'profile'):
            raise ValueError('published bundle mode differs from the requested mode')
        report = json.loads(bundle[160:32+length])
        print(json.dumps(report, separators=(',', ':')))
        return 0
    finally:
        os.close(fd)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('inventory-tally', help='export explicit CSV rows to stdout', allow_abbrev=False)
    for mode in ('summary', 'profile'):
        command = modes.add_parser(mode, help='publish and inspect a native DBES bundle', allow_abbrev=False)
        command.add_argument('--output-dir', type=Path, required=True)
        command.add_argument('--name', default=f'{mode}.bundle')
        command.add_argument('--seconds', type=int, default=180)
    args = parser.parse_args()
    if args.mode == 'inventory-tally':
        return bridge.launch()
    if not 1 <= args.seconds <= 3600 or re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}', args.name) is None:
        parser.error('seconds must be 1–3600 and name must be one ASCII basename')
    return launch_bundle(args.mode, args.output_dir, args.name, args.seconds)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, bridge.GLib.Error, struct.error) as error:
        print(f'DBES accessible launcher refused: {error}', file=sys.stderr)
        sys.exit(1)
