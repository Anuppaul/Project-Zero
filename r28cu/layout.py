"""Literal native Inventory Tally with an explicit accessibility socket on fd 4."""
import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location('inventory_v7_layout', ROOT / 'r28w/layout.py')
v7 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v7)


class AccessibleImage(v7.Image):
    current = None

    def label(self, name):
        super().label(name)
        self.current = name
        if name == 'socket.ready':
            self.rel('e8', 'a11y.admit')
        elif name == 'event':
            self.rel('e9', 'a11y.dispatch')
            super().label('a11y.event_body')
        elif name == 'draw.return':
            self.rel('e8', 'a11y.state')

    def rel(self, op, name):
        if self.current == 'event.wait.active' and op == 'e8' and name == 'waitio':
            name = 'a11y.wait'
        super().rel(op, name)

    def finish(self):
        h, label, jump = self.h, self.label, self.rel
        def syscall(number):
            h('b8' + v7.u(number).hex() + ' 0f05')

        # fd 4 must be a connected AF_UNIX SOCK_SEQPACKET. It is a distinct
        # authority from the X11 stream and CSV output.
        label('a11y.admit')
        h('41c787040b000004000000 bf04000000 be01000000 ba03000000 4d8d97000b0000 4d8d87040b0000')
        syscall(55)
        h('4885c0'); jump('0f85', 'usage')
        h('4183bf040b000004'); jump('0f85', 'usage')
        h('4183bf000b000005'); jump('0f85', 'usage')
        h('41c787040b000080000000 bf04000000 498db7800b0000 498d97040b0000')
        syscall(52)
        h('4885c0'); jump('0f85', 'usage')
        h('4183bf040b000002'); jump('0f82', 'usage')
        h('664183bf800b000001'); jump('0f85', 'usage')
        h('c3')

        # Sample one whole command at an event boundary. MSG_TRUNC rejects
        # oversized packets before dispatch. Natural input still uses X11.
        label('a11y.dispatch')
        h('bf04000000 498db7100b0000 ba01000000 41ba60000000 4531c0 4531c9')
        syscall(45)
        h('4885c0'); jump('0f84', 'io')
        h('4883f801'); jump('0f85', 'a11y.event_body')
        h('410fb687100b0000 3d80000000'); jump('0f84', 'a11y.query')
        h('41837f6801'); jump('0f85', 'a11y.event_body')
        h('3c10'); jump('0f82', 'a11y.action')
        h('3c18'); jump('0f87', 'a11y.bulk')
        h('83e810 4189472c'); jump('e9', 'key.redraw')
        label('a11y.bulk')
        h('83e820 83f805'); jump('0f87', 'a11y.event_body')
        h('b910270000'); jump('e9', 'a11y.apply')
        label('a11y.action')
        h('b901000000')
        label('a11y.apply')
        for index, target in enumerate(('minus0', 'plus0', 'minus1', 'plus1', 'minus2', 'plus2', 'reset', 'export', 'quit')):
            h('83f8' + f'{index:02x}'); jump('0f84', target)
        jump('e9', 'a11y.event_body')
        label('a11y.query')
        jump('e8', 'a11y.state'); jump('e9', 'a11y.event_body')

        # One atomic state packet: window, three counters, focus, focus-active,
        # geometry usable, canvas x/y, export status and partial-write latch.
        label('a11y.state')
        for index, offset in enumerate((4, 32, 36, 40, 44, 92, 104, 96, 100, 28, 0x880)):
            h('418b87' + v7.u(offset).hex() + ' 418987' + v7.u(0xb14 + 4 * index).hex())
        h('bf04000000 498db7140b0000 ba2c000000 41ba40400000 4531c0 4531c9')
        syscall(44)
        h('c3')

        # Event-only ppoll. Resume through the event boundary when fd 4 wakes;
        # if both fds are ready, process X11 first and then sample the command.
        label('a11y.wait')
        h('4189bf400b0000 41c787440b000001000000 49c787480b000004000000 41c7874c0b000001000000 49899728080000')
        label('a11y.wait_again')
        jump('e8', 'now')
        h('498b9728080000 4839d0'); jump('0f83', 'wait.expired')
        h('4829c2 4889d0 31d2 b900ca9a3b 48f7f1 49898760080000 49899768080000')
        h('498dbf400b0000 be02000000 498d9760080000 4531d2 4531c0'); syscall(271)
        h('4883f8fc'); jump('0f84', 'a11y.wait_again')
        h('4885c0'); jump('0f88', 'io'); jump('0f84', 'wait.expired')
        h('31c0 664183bf460b000000 0f95c0 c3')
        return super().finish()


def build():
    # The imported layout instance is private to this builder. Its frozen
    # caller retains the existing draw, keyboard, export and timer logic.
    catalog, components, _ = v7.parse_base()
    v7.Image = AccessibleImage
    body, relocations = v7.caller()
    components[0] = (0, 0, body, len(body), 16, 0)
    return v7.linked(components, relocations)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    image = build()
    with args.output.open('xb') as output:
        output.write(image)
    args.output.chmod(0o755)
