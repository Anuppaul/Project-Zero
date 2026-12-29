"""Exercise the real AT-SPI registry, native controls, and exact CSV export."""
import os
from pathlib import Path
import select
import subprocess
import sys
from tempfile import TemporaryFile
import time

import gi
gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, GLib

DIRECTORY = Path(__file__).resolve().parent


def wait(check, seconds=8):
    deadline = time.monotonic() + seconds
    context = GLib.MainContext.default()
    while time.monotonic() < deadline:
        while context.pending():
            context.iteration(False)
        if result := check():
            return result
        time.sleep(.02)
    raise AssertionError('AT-SPI observation timed out')


def children(node):
    return [node.get_child_at_index(index) for index in range(node.get_child_count())]


def named(node, name):
    for child in children(node):
        if child is None:
            continue
        child.clear_cache()
        if child.get_name() == name:
            return child
    return None


def expect_csv(pipe, want):
    got = bytearray()
    deadline = time.monotonic() + 4
    while len(got) < len(want):
        assert select.select([pipe], [], [], max(0, deadline-time.monotonic()))[0], 'CSV timed out'
        data = os.read(pipe.fileno(), len(want)-len(got))
        assert data, 'CSV ended early'
        got.extend(data)
    assert got == want, (got, want)


def main():
    Atspi.init()
    Atspi.set_timeout(1000, 1000)
    root = Atspi.get_desktop(0)
    assert named(root, 'Project Zero Inventory Tally') is None, 'Close existing accessible Inventory Tally first'
    with TemporaryFile() as log, subprocess.Popen([sys.executable, '-B', str(DIRECTORY/'bridge.py')],
                                                   stdout=subprocess.PIPE, stderr=log) as process:
        try:
            def find_app():
                assert process.poll() is None, 'Inventory Tally exited early'
                return named(root, 'Project Zero Inventory Tally')

            app = wait(find_app)
            frame = wait(lambda: named(app, 'Inventory Tally'))
            controls = {node.get_name(): node for node in children(frame)}
            assert set(controls) == {'Received: 0', 'Packed: 0', 'Rejected: 0', 'Export writes one CSV row.',
                                     'Increase Received', 'Decrease Received', 'Increase Packed', 'Decrease Packed',
                                     'Increase Rejected', 'Decrease Rejected', 'Reset all', 'Export CSV', 'Close'}
            assert controls['Received: 0'].get_role() == Atspi.Role.LABEL
            assert controls['Increase Received'].get_role() == Atspi.Role.PUSH_BUTTON
            print('AT-SPI application, frame, three counters, nine buttons and status discovered')

            changes = []
            def on_change(event, *_):
                if event.source.get_application().get_name() == 'Project Zero Inventory Tally':
                    changes.append((event.type, event.source.get_name(), event.detail1))

            listener = Atspi.EventListener.new(on_change)
            assert listener.register('object:state-changed:focused')
            assert listener.register('object:property-change:accessible-name')
            button = controls['Increase Received']
            bounds = button.get_extents(Atspi.CoordType.WINDOW)
            assert bounds.width == 50 and bounds.height == 36
            assert button.contains(bounds.x + 1, bounds.y + 1, Atspi.CoordType.WINDOW)
            assert frame.get_accessible_at_point(bounds.x + 1, bounds.y + 1, Atspi.CoordType.WINDOW).get_name() == button.get_name()
            wait(lambda: frame.get_state_set().contains(Atspi.StateType.ACTIVE))
            assert button.grab_focus()
            wait(lambda: any(kind.endswith(':focused') and label == button.get_name() and active
                             for kind, label, active in changes))
            assert button.get_state_set().contains(Atspi.StateType.FOCUSED)
            print('AT-SPI focus events, component bounds and hit testing verified')

            assert controls['Increase Received'].get_n_actions() == 2
            assert not controls['Increase Received'].do_action(2)
            assert controls['Increase Received'].do_action(0)
            wait(lambda: named(frame, 'Received: 1'))
            wait(lambda: any(kind.endswith(':accessible-name') and label == 'Received: 1'
                             for kind, label, _ in changes))
            assert not select.select([process.stdout], [], [], .1)[0], 'implicit CSV export'
            assert controls['Export CSV'].do_action(0)
            expect_csv(process.stdout, b'000001,000000,000000\n')
            wait(lambda: named(frame, 'Exported CSV row.'))
            print('AT-SPI increment, live counter and explicit export status verified')

            assert controls['Increase Packed'].do_action(0)
            assert controls['Increase Packed'].do_action(1)
            wait(lambda: named(frame, 'Packed: 10001'))
            assert controls['Increase Rejected'].do_action(0)
            wait(lambda: named(frame, 'Rejected: 1'))
            assert controls['Decrease Rejected'].do_action(0)
            wait(lambda: named(frame, 'Rejected: 0'))
            assert controls['Increase Rejected'].do_action(0)
            wait(lambda: named(frame, 'Rejected: 1'))
            assert controls['Export CSV'].do_action(0)
            expect_csv(process.stdout, b'000001,010001,000001\n')
            assert controls['Reset all'].do_action(0)
            wait(lambda: all(named(frame, f'{counter}: 0') for counter in ('Received', 'Packed', 'Rejected')))
            assert controls['Export CSV'].do_action(0)
            expect_csv(process.stdout, b'000000,000000,000000\n')
            print('AT-SPI bulk action, decrement, reset and exact native CSV verified')

            assert controls['Close'].do_action(0)
            assert process.wait(5) == 0
            assert process.stdout.read() == b'', 'close performed an implicit export'
            assert listener.deregister('object:state-changed:focused')
            assert listener.deregister('object:property-change:accessible-name')
            wait(lambda: named(root, 'Project Zero Inventory Tally') is None)
            print('AT-SPI close removed the application from the registry')
        except BaseException:
            log.seek(0)
            sys.stderr.write(log.read().decode(errors='replace'))
            raise
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == '__main__':
    main()
