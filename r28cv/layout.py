"""Build the accessible DBES desktop publisher using literal native bytes."""
import argparse
import importlib.util
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent.parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


access = load('accessible_tally_layout', 'r28cu/layout.py')
bundle = load('frozen_bundle_layout', 'r28ai/layout.py')


class StrictAccessibleImage(access.AccessibleImage):
    def label(self, name):
        super().label(name)
        if name == 'export.deadline':
            # R28-AE zero-write rejection uses the same permanent latch as a
            # partial write. Resetting counters never resets export admission.
            self.h('41837f1c02 750b 41c78780080000ffffffff')

    def h(self, instruction):
        if self.current == 'quit' and instruction == '31ff':
            instruction = '31ff 4183bf8008000000 7405 bf06000000'
        super().h(instruction)


def strict_producer():
    v7 = access.v7
    old_image, old_request = v7.Image, v7.request

    def request(opcode, minor, body):
        if opcode == 76 and body[12:] == v7.pad(b'Partial CSV; further export disabled.'):
            text = b'Export failed; close and restart.'
            return old_request(opcode, len(text), body[:12] + v7.pad(text))
        return old_request(opcode, minor, body)

    v7.Image, v7.request = StrictAccessibleImage, request
    try:
        _, components, _ = v7.parse_base()
        code, relocations = v7.caller()
        components[0] = (0, 0, code, len(code), 16, 0)
        return v7.linked(components, relocations)
    finally:
        v7.Image, v7.request = old_image, old_request


class PublisherImage(bundle.W.Image):
    current = None

    def label(self, name):
        self.current = name
        super().label(name)

    def h(self, instruction):
        if instruction == 'bf05000000 beffffffff 31d2':
            # fd 5 is one private AF_UNIX SOCK_SEQPACKET endpoint. Preserve
            # it in the publisher but close it on exec except for the GUI's
            # deliberate fd 4 duplication. All fd 6+ authority is refused.
            super().h('41c7870407000004000000 bf05000000 be01000000 ba03000000 4d8d9700070000 4d8d8704070000 b837000000 0f05 4885c0')
            super().rel('0f85', 'usage')
            super().h('4183bf0407000004'); super().rel('0f85', 'usage')
            super().h('4183bf0007000005'); super().rel('0f85', 'usage')
            super().h('41c7870407000080000000 bf05000000 498db700070000 498d9704070000 b834000000 0f05 4885c0')
            super().rel('0f85', 'usage')
            super().h('4183bf0407000002'); super().rel('0f82', 'usage')
            super().h('664183bf0007000001'); super().rel('0f85', 'usage')
            super().h('bf05000000 be02000000 ba01000000 b848000000 0f05 4885c0')
            super().rel('0f85', 'io')
            instruction = 'bf06000000 beffffffff 31d2'
        super().h(instruction)

    def rel(self, op, name):
        super().rel(op, name)
        if self.current == 'child.producer' and op == 'e8' and name == 'child.common':
            self.h('bf05000000 be04000000 31d2 b824010000 0f05 4883f804')
            super().rel('0f85', 'child.fail')
            self.h('bf05000000 b803000000 0f05 4885c0')
            super().rel('0f85', 'child.fail')


def build():
    apps = bundle.A.inputs()
    apps['producer'] = strict_producer()
    old_image = bundle.W.Image
    bundle.W.Image = PublisherImage
    try:
        publisher = bundle.publisher(apps)
    finally:
        bundle.W.Image = old_image

    old_helpers = bundle.AF.receipt_helpers

    def inspector_helpers(image, service):
        old_template = bundle.A.template

        def template(selector):
            consumer = apps[('summary', 'profile')[selector]]
            return (struct.pack('<8s6I', b'PZWRCP03', 3, selector, 0, 0, 0, 0)
                    + bytes.fromhex(bundle.A.sha(apps['producer'])) + bytes.fromhex(bundle.A.sha(consumer)))

        bundle.A.template = template
        try:
            old_helpers(image, service)
        finally:
            bundle.A.template = old_template

    bundle.AF.receipt_helpers = inspector_helpers
    try:
        inspector = bundle.inspector()
    finally:
        bundle.AF.receipt_helpers = old_helpers

    catalog, components, _ = bundle.W.parse_base()
    count = struct.unpack_from('<I', catalog, 12)[0]
    payload = 24 + 56 * count
    for index in range(count):
        ident, version, size, align, kind, reserved = struct.unpack_from('<6I', catalog, 24 + 56 * index)
        if ident == 1:
            assert not reserved
            digest_component = (ident, version, catalog[payload:payload+size], size, align, kind)
            break
        payload += size
    else:
        raise ValueError('frozen SHA-256 component unavailable')
    outputs = {}
    for key, (body, relocations) in (('publisher', publisher), ('inspect', inspector)):
        literal = (0, 0, body, len(body), 16, 0)
        outputs[f'accessible-bundle-{key}.elf'] = bundle.W.linked([literal, components[2], digest_component], relocations)
    return outputs


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    for name, data in build().items():
        target = args.directory / name
        with target.open('xb') as output:
            output.write(data)
        target.chmod(0o755)
