"""Optional GNOME-compatible AT-SPI adapter for the native Inventory Tally."""
from dataclasses import dataclass
import ctypes as C
import fcntl
import os
from pathlib import Path
import socket
import struct
import subprocess
import sys

import gi
gi.require_version('Atspi', '2.0')
from gi.repository import Atspi, Gio, GLib, GLibUnix

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'r28cq'))
import owner_session_fix as owner

PREFIX = 'org.a11y.atspi.'
ROOT_PATH = '/org/a11y/atspi/accessible/root'
NULL = ('', '/org/a11y/atspi/null')
REGISTRY = ('org.a11y.atspi.Registry', ROOT_PATH)
CACHE_PATH = '/org/a11y/atspi/cache'
CACHE_ITEMS = 'a((so)(so)(so)iiassusau)'
Var = GLib.Variant
STATE = struct.Struct('<11I')
IMAGE_SHA = '29ce99011975f00472c44f3741f30d38bc0e93d4f9ab28bf65228149c15ce368'

# Standard interfaces used by AT-SPI clients. AT-SPI objects are kept stable
# across native snapshots, so keyboard navigation and actions use one tree.
INTERFACES = {
    'Accessible': (
        {'Name': 's', 'Description': 's', 'Parent': '(so)', 'ChildCount': 'i',
         'Locale': 's', 'AccessibleId': 's'},
        {'GetChildAtIndex': (('i',), ('(so)',)), 'GetChildren': ((), ('a(so)',)),
         'GetIndexInParent': ((), ('i',)), 'GetRelationSet': ((), ('a(ua(so))',)),
         'GetRole': ((), ('u',)), 'GetRoleName': ((), ('s',)),
         'GetLocalizedRoleName': ((), ('s',)), 'GetState': ((), ('au',)),
         'GetAttributes': ((), ('a{ss}',)), 'GetApplication': ((), ('(so)',)),
         'GetInterfaces': ((), ('as',))}),
    'Application': (
        {'ToolkitName': 's', 'Version': 's', 'ToolkitVersion': 's', 'AtspiVersion': 's',
         'InterfaceVersion': 'u', 'Id': 'i'},
        {'GetLocale': (('u',), ('s',)), 'GetApplicationBusAddress': ((), ('s',))}),
    'Action': (
        {'NActions': 'i'},
        {'GetDescription': (('i',), ('s',)), 'GetName': (('i',), ('s',)),
         'GetLocalizedName': (('i',), ('s',)), 'GetKeyBinding': (('i',), ('s',)),
         'GetActions': ((), ('a(sss)',)), 'DoAction': (('i',), ('b',))}),
    'Component': ({}, {'GrabFocus': ((), ('b',)),
                       'GetExtents': (('u',), ('(iiii)',)),
                       'GetPosition': (('u',), ('i', 'i')),
                       'GetSize': ((), ('i', 'i')),
                       'Contains': (('i', 'i', 'u'), ('b',)),
                       'GetAccessibleAtPoint': (('i', 'i', 'u'), ('(so)',)),
                       'GetLayer': ((), ('u',)), 'GetMDIZOrder': ((), ('n',)),
                       'GetAlpha': ((), ('d',))}),
    'Cache': ({'version': 'u'}, {'GetItems': ((), (CACHE_ITEMS,))}),
}


def interface_info():
    xml = ['<node>']
    for name, (properties, methods) in INTERFACES.items():
        xml.append(f'<interface name="{PREFIX}{name}">')
        for key, kind in properties.items():
            access = 'readwrite' if key == 'Id' else 'read'
            xml.append(f'<property name="{key}" type="{kind}" access="{access}"/>')
        for method, signatures in methods.items():
            xml.append(f'<method name="{method}">')
            for direction, fields in zip(('in', 'out'), signatures):
                xml.extend(f'<arg type="{kind}" direction="{direction}"/>' for kind in fields)
            xml.append('</method>')
        xml.append('</interface>')
    xml.append('</node>')
    return Gio.DBusNodeInfo.new_for_xml(''.join(xml))


@dataclass(frozen=True)
class Node:
    key: str
    name: str
    role: Atspi.Role
    action: int | None = None
    counter: int | None = None

    @property
    def path(self):
        return ROOT_PATH if self.key == 'root' else f'/org/a11y/atspi/accessible/{self.key}'

    @property
    def interfaces(self):
        result = ['Accessible']
        if self.key == 'root':
            result.append('Application')
        if self.action is not None:
            result.append('Action')
        if self.key != 'root':
            result.append('Component')
        return result


APP = Node('root', 'Project Zero Inventory Tally', Atspi.Role.APPLICATION)
WINDOW = Node('window', 'Inventory Tally', Atspi.Role.FRAME)
STATUS = Node('status', 'Export status', Atspi.Role.STATUS_BAR)
COUNTER_NAMES = ('Received', 'Packed', 'Rejected')
CONTROLS = []
for index, name in enumerate(COUNTER_NAMES):
    CONTROLS.extend((
        Node(f'counter_{index}', name, Atspi.Role.LABEL, counter=index),
        Node(f'decrease_{index}', f'Decrease {name}', Atspi.Role.PUSH_BUTTON, action=index * 2),
        Node(f'increase_{index}', f'Increase {name}', Atspi.Role.PUSH_BUTTON, action=index * 2 + 1),
    ))
CONTROLS.extend((Node('reset', 'Reset all', Atspi.Role.PUSH_BUTTON, action=6),
                 Node('export', 'Export CSV', Atspi.Role.PUSH_BUTTON, action=7),
                 Node('close', 'Close', Atspi.Role.PUSH_BUTTON, action=8), STATUS))
NODES = {node.path: node for node in (APP, WINDOW, *CONTROLS)}
BUTTONS = {node.action: node for node in CONTROLS if node.action is not None}
STATUS_TEXT = ('Export writes one CSV row.', 'Exported CSV row.', 'Export failed.',
               'Partial export. Further exports disabled.')
BUTTON_BOUNDS = [(x, y, 50, 36) for y in (76, 136, 196) for x in (250, 410)]
BUTTON_BOUNDS.extend(((25, 280, 125, 44), (195, 280, 135, 44), (380, 280, 135, 44)))


class X11Geometry:
    """Query bounds of the one native window created for this launcher."""

    def __init__(self):
        lib = C.CDLL('libX11.so.6')
        pointer, xid, integer = C.c_void_p, C.c_ulong, C.c_int
        p_int, p_uint, p_xid = C.POINTER(integer), C.POINTER(C.c_uint), C.POINTER(xid)

        def bind(name, result, *args):
            function = getattr(lib, name)
            function.restype, function.argtypes = result, args
            return function

        handler_type = C.CFUNCTYPE(integer, pointer, pointer)
        self.error_handler = handler_type(lambda _display, _error: 0)
        bind('XSetErrorHandler', pointer, handler_type)(self.error_handler)
        self.display = bind('XOpenDisplay', pointer, C.c_char_p)(None)
        if not self.display:
            raise OSError('Cannot query native X11 window geometry')
        self.close_display = bind('XCloseDisplay', integer, pointer)
        self.size = bind('XGetGeometry', integer, pointer, xid, p_xid, p_int, p_int,
                         p_uint, p_uint, p_uint, p_uint)
        self.translate = bind('XTranslateCoordinates', integer, pointer, xid, xid,
                              integer, integer, p_int, p_int, p_xid)

    def bounds(self, window):
        root, offset_x, offset_y = C.c_ulong(), C.c_int(), C.c_int()
        dims = [C.c_uint() for _ in range(4)]
        if not self.size(self.display, window, C.byref(root), C.byref(offset_x),
                         C.byref(offset_y), *(C.byref(dim) for dim in dims)):
            return 0, 0, 0, 0
        x, y, child = C.c_int(), C.c_int(), C.c_ulong()
        if not self.translate(self.display, window, root.value, 0, 0, C.byref(x), C.byref(y), C.byref(child)):
            return 0, 0, 0, 0
        return x.value, y.value, dims[0].value, dims[1].value

    def close(self):
        self.close_display(self.display)


def accessibility_bus():
    session = Gio.bus_get_sync(Gio.BusType.SESSION)
    address, = session.call_sync('org.a11y.Bus', '/org/a11y/bus', 'org.a11y.Bus',
                                 'GetAddress', None, None, Gio.DBusCallFlags.NONE, 3000).unpack()
    flags = Gio.DBusConnectionFlags.AUTHENTICATION_CLIENT | Gio.DBusConnectionFlags.MESSAGE_BUS_CONNECTION
    return Gio.DBusConnection.new_for_address_sync(address, flags, None, None)


class Bridge:
    def __init__(self, channel, child, geometry, initial):
        self.channel = channel
        self.child = child
        self.bus = accessibility_bus()
        self.name = self.bus.get_unique_name()
        self.parent = REGISTRY
        self.application_id = -1
        self.state = initial
        self.geometry = geometry
        self.error = None
        self.loop = GLib.MainLoop()
        self.ids = []
        for info in interface_info().interfaces:
            kind = info.name.removeprefix(PREFIX)
            if kind == 'Cache':
                self.ids.append(self.bus.register_object(CACHE_PATH, info, self.method, self.property))
                continue
            for node in NODES.values():
                if kind in node.interfaces:
                    self.ids.append(self.bus.register_object(node.path, info, self.method,
                                                             self.property, self.set_property))

    def reference(self, node):
        return self.name, node.path

    def interface_names(self, node):
        return [PREFIX + kind for kind in node.interfaces]

    def parent_reference(self, node):
        return self.parent if node is APP else self.reference(APP if node is WINDOW else WINDOW)

    def index(self, node):
        if node is APP:
            return -1
        return 0 if node is WINDOW else CONTROLS.index(node)

    def action_names(self, node):
        if node.action is None:
            return []
        return [('click', node.name, '')] + ([('bulk', f'{node.name} by 10000', '')] if node.action < 6 else [])

    def label(self, node):
        if node.counter is not None:
            return f'{node.name}: {self.state[1 + node.counter]}'
        if node is STATUS:
            if self.state[10] == 0xffffffff:
                return 'Export failed; close and restart.'
            return STATUS_TEXT[3 if self.state[10] else self.state[9]]
        return node.name

    def children(self, node):
        if node is APP:
            return (WINDOW,)
        return CONTROLS if node is WINDOW else ()

    def enabled(self, node):
        return node.action is None or (self.state[6] and not (node.action == 7 and self.state[10]))

    def focused(self):
        return BUTTONS.get(self.state[4]) if self.state[5] and self.state[6] else None

    def states(self, node):
        states = [Atspi.StateType.VISIBLE, Atspi.StateType.SHOWING] if node in (APP, WINDOW, STATUS) or self.state[6] else []
        if self.enabled(node):
            states.extend((Atspi.StateType.SENSITIVE, Atspi.StateType.ENABLED))
        if node.action is not None:
            states.append(Atspi.StateType.FOCUSABLE)
        if self.focused() is node:
            states.append(Atspi.StateType.FOCUSED)
        if node is WINDOW and self.state[5]:
            states.append(Atspi.StateType.ACTIVE)
        masks = [0, 0]
        for state in states:
            index, bit = divmod(int(state), 32)
            masks[index] |= 1 << bit
        return masks

    def property(self, _bus, _sender, path, interface, key):
        if path == CACHE_PATH:
            return Var('u', 1)
        node = NODES[path]
        kind = interface.removeprefix(PREFIX)
        if kind == 'Accessible':
            value = {'Name': self.label(node), 'Description': '', 'Parent': self.parent_reference(node),
                     'ChildCount': len(self.children(node)), 'Locale': 'C', 'AccessibleId': node.key}[key]
        elif kind == 'Application':
            value = {'ToolkitName': 'Project Zero Native X11', 'Version': '8', 'ToolkitVersion': '8',
                     'AtspiVersion': '2.0', 'InterfaceVersion': 1, 'Id': self.application_id}[key]
        else:
            value = len(self.action_names(node))
        return Var(INTERFACES[kind][0][key], value)

    def set_property(self, _bus, _sender, _path, interface, key, value):
        if interface == PREFIX + 'Application' and key == 'Id':
            self.application_id = value.unpack()
            return True
        return False

    def command(self, byte):
        try:
            return self.channel.send(bytes((byte,))) == 1
        except (BlockingIOError, BrokenPipeError, ConnectionResetError):
            return False

    def extents(self, node, coordinates):
        screen_x, screen_y, width, height = self.geometry.bounds(self.state[0])
        if node is WINDOW:
            return (screen_x, screen_y, width, height) if coordinates == 0 else (0, 0, width, height)
        if not self.state[6] or not width or not height:
            return 0, 0, 0, 0
        if node.action is not None:
            x, y, width, height = BUTTON_BOUNDS[node.action]
        elif node.counter is not None:
            x, y, width, height = 25, 76 + 60 * node.counter, 370, 36
        else:
            x, y, width, height = 25, 329, 490, 23
        x += self.state[7]
        y += self.state[8]
        return (x + screen_x, y + screen_y, width, height) if coordinates == 0 else (x, y, width, height)

    def component(self, node, method, args):
        if method == 'GrabFocus':
            return (bool(node.action is not None and self.state[5] and self.enabled(node)
                         and self.command(0x10 + node.action)),)
        if method in ('Contains', 'GetAccessibleAtPoint'):
            x, y, coord = args

            def hit(target):
                left, top, width, height = self.extents(target, coord)
                return left <= x < left + width and top <= y < top + height

            if method == 'Contains':
                return (hit(node),)
            found = next((child for child in self.children(node) if hit(child)), None)
            return (self.reference(found) if found else NULL,)
        if method in ('GetExtents', 'GetPosition', 'GetSize'):
            bounds = self.extents(node, args[0] if args else 1)
            if method == 'GetExtents':
                return (bounds,)
            return bounds[:2] if method == 'GetPosition' else bounds[2:]
        return ({'GetAlpha': 1.0, 'GetLayer': 7 if node is WINDOW else 3, 'GetMDIZOrder': 0}[method],)

    def method(self, _bus, _sender, path, interface, method, parameters, invocation):
        kind = interface.removeprefix(PREFIX)
        if kind == 'Cache':
            items = [
                (self.reference(item), self.reference(APP), self.parent_reference(item), self.index(item),
                 len(self.children(item)), self.interface_names(item), self.label(item), int(item.role),
                 '', self.states(item))
                for item in NODES.values()
            ]
            invocation.return_value(Var(f'({CACHE_ITEMS})', (items,)))
            return
        node, args = NODES[path], parameters.unpack()
        signature = ''.join(INTERFACES[kind][1][method][1])
        if kind == 'Component':
            invocation.return_value(Var(f'({signature})', self.component(node, method, args)))
            return
        if kind == 'Accessible':
            children = self.children(node)
            role = node.role.value_nick.replace('-', ' ')
            if method == 'GetChildAtIndex':
                value = self.reference(children[args[0]]) if 0 <= args[0] < len(children) else NULL
            else:
                value = {'GetChildren': [self.reference(child) for child in children],
                         'GetIndexInParent': self.index(node),
                         'GetRelationSet': [], 'GetRole': int(node.role), 'GetRoleName': role,
                         'GetLocalizedRoleName': role, 'GetState': self.states(node), 'GetAttributes': {},
                         'GetApplication': self.reference(APP), 'GetInterfaces': self.interface_names(node)}[method]
        elif kind == 'Application':
            value = 'C' if method == 'GetLocale' else ''
        else:
            actions = self.action_names(node)
            if method == 'GetActions':
                value = actions
            else:
                index, = args
                valid = 0 <= index < len(actions)
                if method == 'DoAction':
                    value = bool(valid and self.enabled(node) and self.command(node.action + index * 0x20))
                else:
                    column = {'GetName': 0, 'GetLocalizedName': 0, 'GetDescription': 1, 'GetKeyBinding': 2}[method]
                    value = actions[index][column] if valid else ''
        invocation.return_value(Var(f'({signature})', (value,)))

    def event(self, node, kind, detail, number=0, payload=None):
        self.bus.emit_signal(None, node.path, PREFIX + 'Event.Object', kind,
                             Var('(siiva{sv})', (detail, number, 0, payload or Var('s', ''), {})))

    def update(self, state):
        before = self.focused()
        was_active = self.state[5]
        was_shown = self.state[6]
        labels = {node: self.label(node) for node in CONTROLS if node.counter is not None or node is STATUS}
        was_enabled = {node: self.enabled(node) for node in BUTTONS.values()}
        self.state = state
        after = self.focused()
        if was_active != state[5]:
            self.event(WINDOW, 'StateChanged', 'active', state[5])
            self.bus.emit_signal(None, WINDOW.path, PREFIX + 'Event.Window',
                                 'Activate' if state[5] else 'Deactivate',
                                 Var('(siiva{sv})', ('', 0, 0, Var('s', ''), {})))
        if was_shown != state[6]:
            for node in CONTROLS:
                if node is not STATUS:
                    for name in ('visible', 'showing'):
                        self.event(node, 'StateChanged', name, state[6])
        if after != before:
            if before:
                self.event(before, 'StateChanged', 'focused', 0)
            if after:
                self.event(after, 'StateChanged', 'focused', 1)
        for node, enabled in was_enabled.items():
            if self.enabled(node) != enabled:
                for name in ('enabled', 'sensitive'):
                    self.event(node, 'StateChanged', name, int(bool(self.enabled(node))))
        for node, value in labels.items():
            if value != self.label(node):
                self.event(node, 'PropertyChange', 'accessible-name', payload=Var('s', self.label(node)))

    def drain(self, _fd, _condition):
        try:
            for _ in range(64):
                data = self.channel.recv(STATE.size + 1)
                if not data:
                    return False
                self.update(STATE.unpack(data))
        except BlockingIOError:
            pass
        except (OSError, struct.error, GLib.Error) as error:
            self.error = error
            self.loop.quit()
            return False
        return True

    def registered(self, connection, result):
        try:
            self.parent, = connection.call_finish(result).unpack()
            print('Inventory Tally AT-SPI ready', file=sys.stderr, flush=True)
        except GLib.Error as error:
            self.error = error
            self.loop.quit()

    def run(self):
        self.bus.call(*REGISTRY, PREFIX+'Socket', 'Embed', Var('((so))', (self.reference(APP),)),
                      GLib.VariantType.new('((so))'), Gio.DBusCallFlags.NONE, 3000,
                      None, self.registered)
        GLibUnix.fd_add_full(GLib.PRIORITY_DEFAULT, self.channel.fileno(),
                            GLib.IOCondition.IN | GLib.IOCondition.HUP, self.drain)
        def watch_child():
            if self.child.poll() is None:
                return True
            self.loop.quit()
            return False
        GLib.timeout_add(50, watch_child)
        try:
            self.loop.run()
            if self.error:
                raise self.error
        finally:
            for registration in self.ids:
                self.bus.unregister_object(registration)
            self.bus.close_sync(None)


def run_native(native, image, arguments, bundle_directory=None):
    path, cookie = native.local_authority()
    with native.pinned((image,)) as images, socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as display:
        display.settimeout(5)
        display.connect(path)
        display.settimeout(None)
        host, app = socket.socketpair(socket.AF_UNIX, socket.SOCK_SEQPACKET)
        with host, app:
            held = fcntl.fcntl(images[image], fcntl.F_DUPFD_CLOEXEC, 40)
            try:
                targets = {3: display.fileno(), 4: app.fileno()}
                if bundle_directory is not None:
                    targets.update({4: bundle_directory, 5: app.fileno()})
                with native.grants(targets) as fds:
                    child = subprocess.Popen([f'/proc/self/fd/{held}', *arguments], stdin=subprocess.PIPE,
                                             pass_fds=(*fds, held), env={},
                                             stdout=None if bundle_directory is None else subprocess.DEVNULL)
            finally:
                os.close(held)
            try:
                app.close()
                display.close()
                try:
                    child.stdin.write(cookie)
                    child.stdin.close()
                except BrokenPipeError:
                    status = child.wait(timeout=5)
                    if status:
                        return status
                    raise
                host.settimeout(5)
                initial_data = host.recv(STATE.size+1)
                if not initial_data:
                    status = child.wait(timeout=5)
                    if status:
                        return status
                    raise ValueError('native process exited before AT-SPI registration')
                initial = STATE.unpack(initial_data)
                host.setblocking(False)
                geometry = X11Geometry()
                try:
                    Bridge(host, child, geometry, initial).run()
                finally:
                    geometry.close()
                return child.returncode
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()


def launch():
    native = owner.load_frozen()
    native.cookie_from_output = owner.cookie_from_selected_output
    binary = ROOT / 'r28cu/inventory-tally.elf'
    native.PINS['accessible'] = ('r28cu/inventory-tally.elf', binary.stat().st_size, IMAGE_SHA)
    return run_native(native, 'accessible', ('fd',))


if __name__ == '__main__':
    try:
        sys.exit(launch())
    except (OSError, ValueError, GLib.Error, struct.error) as exc:
        print(f'Inventory Tally accessibility bridge failed: {exc}', file=sys.stderr)
        sys.exit(1)
