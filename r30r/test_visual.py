"""External Pango, ICU and XTEST oracle for the visual-cursor desktop application.

Use /usr/bin/python3 -B r30r/test_visual.py r30r/ime-visual
or /usr/bin/python3 -B r30r/test_visual.py --baseline r30q/ime-window.
No interaction with the owner's desktop. Only English and Bengali payloads
plus directional formatting, combining marks and join controls are used.
"""
import argparse
import ctypes as C
from collections import Counter
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'r30q'), str(ROOT / 'r30p')]
import test_desktop as desktop
from gtk_oracle import Graphemes

OVERRIDE = 'a\u202ebcd\u202cz'
CASES = [
    ('English RLO', OVERRIDE),
    ('English combining', 'Ae\u0301B'),
    ('Bengali dependent vowel', 'AকিB'),
    ('Bengali conjunct', 'Aক্ষিB'),
    ('terminal virama', 'Aক্B'),
    ('conjunct with ZWJ', 'Aক্\u200dষিB'),
    ('conjunct with ZWNJ', 'Aক্\u200cষিB'),
    ('virama plus nukta', 'Aক্\u09bcষিB'),
    ('Bengali RLO', 'A\u202eক্ষিbc\u202cZ'),
    ('mixed RLI', 'Z\u2067AকিB\u2069XYZ'),
    ('mixed RLM', 'a\u200fকিbc\u200fz'),
    ('trailing multibyte', 'abcক্ষি'),
    ('reverse paragraph', '\u202eAকিB\u202c'),
]


def exercise(exe, baseline):
    import gi
    gi.require_version('Gtk', '3.0')
    gi.require_version('Gdk', '3.0')
    gi.require_version('GdkX11', '3.0')
    gi.require_version('Pango', '1.0')
    from gi.repository import Gtk, Gdk, GdkX11, GLib, Pango

    boundary_oracle = Graphemes()
    label = Gtk.Label()
    display = Gdk.Display.get_default()
    clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
    context = GLib.MainContext.default()
    d = desktop.Display()
    x = d.x
    x.XSetInputFocus.argtypes = [C.c_void_p, C.c_ulong, C.c_int, C.c_ulong]
    x.XGetInputFocus.argtypes = [C.c_void_p, C.POINTER(C.c_ulong), C.POINTER(C.c_int)]
    x.XInternAtom.argtypes = [C.c_void_p, C.c_char_p, C.c_int]
    x.XInternAtom.restype = C.c_ulong
    x.XGetSelectionOwner.argtypes = [C.c_void_p, C.c_ulong]
    x.XGetSelectionOwner.restype = C.c_ulong
    atom = x.XInternAtom(d.d, b'CLIPBOARD', 0)
    process = subprocess.Popen([exe], stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    checks = 0
    skipped = 0
    edge = 0

    def alive():
        if process.poll() is not None:
            raise AssertionError(('Editor exited', process.returncode, process.communicate()))
        return True

    def pump(seconds):
        until = time.monotonic() + seconds
        while True:
            alive()
            while context.pending():
                context.iteration(False)
            if time.monotonic() >= until:
                return
            time.sleep(.001)

    def key(sym, shift=False, ctrl=False):
        alive()
        actual, revert = C.c_ulong(), C.c_int()
        x.XGetInputFocus(d.d, C.byref(actual), C.byref(revert))
        assert actual.value == window, 'Unexpected focus change on private display'
        keys = ([Gdk.KEY_Control_L] if ctrl else []) + ([Gdk.KEY_Shift_L] if shift else [])
        keys.append(ord(sym) if isinstance(sym, str) else sym)
        for is_down, seq in [(1, keys), (0, reversed(keys))]:
            for keyval in seq:
                code = d.keycode(d.d, keyval)
                assert code and d.key(d.d, code, is_down, 0)
        d.sync(d.d, 0)

    def put(text):
        clipboard.set_text(text, -1)
        display.sync()
        owner = x.XGetSelectionOwner(d.d, atom)
        assert owner
        return owner

    def paste(text):
        key('a', ctrl=True)
        put(text)
        key('v', ctrl=True)
        pump(.09)

    def read_selection():
        owner = put('unrelated clipboard owner')
        key('c', ctrl=True)
        desktop.wait(lambda: alive() and x.XGetSelectionOwner(d.d, atom) not in (0, owner))
        answer = []
        clipboard.request_text(lambda cb, text, data: answer.append(text), None)
        deadline = time.monotonic() + 3
        while not answer and time.monotonic() < deadline:
            pump(.002)
        assert len(answer) == 1 and answer[0] is not None, 'Missing clipboard text'
        return answer[0].encode()

    def check(expected, case):
        nonlocal checks
        got = read_selection()
        assert got == expected, (case, 'observed', got, 'expected', expected)
        checks += 1

    def verify_caret_pixels():
        # Changing only the caret leaves the text pixels fixed. Recover the
        # static background by majority vote so no theme color is assumed.
        # Where GTK draws both strong and weak cursors, test the strong column.
        label.set_markup('<span size="x-large">' + OVERRIDE + '</span>')
        layout = label.get_layout()
        baseline_x = []
        for first, arrow, offsets in [
                (Gdk.KEY_Home, Gdk.KEY_Right, [0, 1, 6, 5, 10, 11]),
                (Gdk.KEY_End, Gdk.KEY_Left, [11, 10, 5, 6, 7, 0])]:
            if baseline:
                offsets = [0, 1, 4, 5, 6, 7, 10, 11]
            key(first)
            frames = []
            for i in range(len(offsets)):
                if i:
                    key(arrow)
                pump(.08)
                x0, y0, width, height = d.geom(window)
                _, _, sw, sh = d.geom(d.root)
                assert 0 <= x0 < x0+width <= sw and 0 <= y0 < y0+height <= sh
                pix = Gdk.pixbuf_get_from_window(Gdk.get_default_root_window(),
                                                 x0, y0, width, height)
                assert pix and pix.get_n_channels() == 3
                stride = pix.get_rowstride()
                frame = pix.get_pixels()
                if baseline:
                    # R30-Q inserts a green glyph. Its lateral backtracking is
                    # recorded separately from the overlay delta check.
                    xs = Counter()
                    for y in range(64, height-55):
                        for x0 in range(25, width-24):
                            at = y*stride+x0*3
                            r, g, b = frame[at:at+3]
                            if g-r > 38 and b-r > 25 and g < 200:
                                xs[x0] += 1
                    assert xs and xs.most_common(1)[0][1] > 8
                    baseline_x.append(xs.most_common(1)[0][0])
                frames.append(frame)
            if baseline:
                assert any(b < a for a, b in zip(baseline_x, baseline_x[1:]))
                print('R30-Q visual backtracking reproduced, Right x pixels', baseline_x)
                return
            assert len(set(map(len,frames))) == 1
            changes = [set() for _ in frames]
            for pos, values in enumerate(zip(*frames)):
                if len(set(values)) == 1:
                    continue
                static = Counter(values).most_common(1)[0][0]
                y, byte = divmod(pos,stride)
                for k, value in enumerate(values):
                    if value != static:
                        changes[k].add((byte//3,y))
            columns = [Counter(xpos for xpos,y in points) for points in changes]
            marks = [[xpos for xpos,count in counts.items() if count >= 8]
                     for counts in columns]
            assert all(marks), ('absent cursor pixels', marks)
            expected = [round(layout.get_cursor_pos(j)[0].x/Pango.SCALE) for j in offsets]
            origin = min(marks[offsets.index(0)])
            actual = [min(xs,key=lambda col:abs(col-origin-want))-origin
                      for xs,want in zip(marks,expected)]
            assert all(abs(a-b) <= 2 for a,b in zip(expected,actual)), (
                'strong caret position', offsets, expected, actual, marks)
            assert all((b-a)*(expected[1]-expected[0])>0
                       for a,b in zip(actual,actual[1:]))
            print('Strong caret displacement in pixels', actual, 'Pango', expected)

    def move(layout, raw, stops, point, direction):
        # Pango returns a UTF-8 byte index and a *character* trailing count.
        # Reject interior EGC positions before choosing the next visual stop.
        nonlocal skipped, edge
        i, trailing = point, 0
        seen = set()
        while (i, trailing) not in seen:
            seen.add((i, trailing))
            i, trailing = layout.move_cursor_visually(True, i, trailing, direction)
            if i in (-1, 2**31-1):
                edge += 1
                return point
            assert 0 <= i <= len(raw) and trailing >= 0
            suffix = raw[i:].decode()
            assert trailing <= len(suffix)
            new = i + len(suffix[:trailing].encode())
            if new in stops:
                return new
            skipped += 1
        raise AssertionError(('Pango loop', raw, point, direction))

    def cross_toolkit():
        import tkinter as tk
        peer=tk.Tk()
        peer.withdraw()
        try:
            for text in ['Aক্ষিB', 'English ১২৩ বাংলা 456', 'a\ne\u0301\nক্\u200dষি', 'ক'*341+'a']:
                key('a',ctrl=True)
                put("ownership handoff")
                peer.update()
                pump(.02)
                peer.update()
                peer.clipboard_clear()
                peer.clipboard_append(text)
                peer.update()
                inspect=[]
                clipboard.request_text(lambda cb,txt,data: inspect.append(txt),None)
                for j in range(40):
                    peer.update()
                    pump(.002)
                    if inspect: break
                assert inspect==[text], (text,inspect)
                owner=x.XGetSelectionOwner(d.d,atom)
                assert owner
                key('v',ctrl=True)
                end=time.monotonic()+.14
                while time.monotonic()<end:
                    peer.update()
                    pump(.002)
                key('a',ctrl=True)
                key('c',ctrl=True)
                desktop.wait(lambda: alive() and x.XGetSelectionOwner(d.d,atom) not in (0,owner))
                assert peer.clipboard_get(type='UTF8_STRING')==text
        finally:
            peer.destroy()
        print('PASS 4 bidirectional Tk/GTK clipboard round trips including full capacity',flush=True)
        key('a',ctrl=True)
        key('a')
        key(Gdk.KEY_Return)
        key('z')
        key('a',ctrl=True)
        check(b'a\nz','Return inserts one line break')
        key(Gdk.KEY_End)
        key(Gdk.KEY_Up)
        key(Gdk.KEY_Delete)
        key('a',ctrl=True)
        check(b'az','Delete joins lines at boundary')
        print('PASS typed line break and rejoin',flush=True)

    def geometry():
        import html
        nonlocal checks
        left, top, width, height = d.geom(window)
        # Use the application's CSS inset (24 border, 1 outline, 16 padding)
        # and the independent GTK label to place the mouse within a cluster.
        def place(text, i, button=1, extend=False, to=None):
            label.set_markup('<span size="x-large">' + html.escape(text) + '</span>')
            layout = label.get_layout()
            def coords(point):
                rect = layout.get_cursor_pos(len(text[:point].encode()))[0]
                return (left+41+round(rect.x/Pango.SCALE)+1,top+height//2)
            if extend:
                d.shift(True)
            if to is None:
                px,py = coords(i)
                d.click(window, px-left, py-top, button)
            else:
                assert d.motion(d.d,0,*coords(i),0)
                assert d.button(d.d,1,1,0)
                d.sync(d.d,0)
                pump(.04)
                assert d.motion(d.d,0,*coords(to),0)
                d.sync(d.d,0)
                pump(.05)
                assert d.button(d.d,1,0,0)
                d.sync(d.d,0)
            if extend:
                d.shift(False)
            pump(.06)

        raw='Abক্ষিXকিz'
        paste(raw)
        place(raw,2)
        key(Gdk.KEY_Right,shift=True)
        check('ক্ষি'.encode(), 'click then select conjunct')
        place(raw,2,to=7)
        check('ক্ষিX'.encode(), 'drag across conjunct')
        place(raw,7,to=2)
        check('ক্ষিX'.encode(), 'reverse drag across conjunct')
        place(raw,1)
        place(raw,7,extend=True)
        check('bক্ষিX'.encode(), 'Shift click')
        place(raw,0,button=3)
        check('bক্ষিX'.encode(), 'secondary button preserves selection')
        key('z')
        key('a', ctrl=True)
        check('Azকিz'.encode(), 'replace pointer selection')
        print('PASS pointer, opposite drags, Shift click, secondary button, replacement',flush=True)
        row='ABCকিDEF'
        text=row+'\nx\n'+row
        paste(text)
        key(Gdk.KEY_Home)
        for _ in range(4):
            key(Gdk.KEY_Right)
        for _ in range(2):
            key(Gdk.KEY_Down,shift=True)
        check('DEF\nx\nABCকি'.encode(), 'sticky column down')
        key(Gdk.KEY_End)
        for _ in range(3):
            key(Gdk.KEY_Left)
        for _ in range(2):
            key(Gdk.KEY_Up,shift=True)
        check('DEF\nx\nABCকি'.encode(), 'sticky column up')
        key(Gdk.KEY_Up,shift=True)
        check('DEF\nx\nABCকি'.encode(), 'up boundary')
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Down,shift=True)
        check((row+'\n').encode(), 'start of next line')
        print('PASS vertical arrows, short intermediate row and line boundaries',flush=True)
        x.XResizeWindow.argtypes = [C.c_void_p, C.c_ulong, C.c_uint, C.c_uint]
        def resize(w):
            assert x.XResizeWindow(d.d,window,w,height)
            d.sync(d.d,0)
            pump(.15)
            assert d.geom(window)[2]==w
        # Repeated letters have a stable advance. The next row starts at the
        # first wrapped byte, measured from GTK at each new content width.
        payload='a'*190
        paste(payload)
        counts=[]
        for w in [350,660,width]:
            resize(w)
            label.set_markup('<span size="x-large">'+payload+'</span>')
            layout=label.get_layout()
            layout.set_wrap(Pango.WrapMode.WORD_CHAR)
            layout.set_width((w-2*41)*Pango.SCALE)
            count=layout.get_line_readonly(1).start_index
            counts.append(count)
            key(Gdk.KEY_Home)
            key(Gdk.KEY_Down,shift=True)
            check(payload[:count].encode(), ('reflow width',w,count))
        assert counts[1]>counts[0]
        print('PASS live resize and wrap',counts,flush=True)

    def walk(name, text):
        raw = text.encode()
        layout = label.create_pango_layout(text)
        assert layout.get_line_count() == 1
        stops = set(boundary_oracle.stops(raw))
        paste(text)
        paths = []
        routes = [(0, 1), (len(raw), -1)]
        if name == 'reverse paragraph':
            routes.extend([(0, -1), (len(raw), 1)])
        for initial, direction in routes:
            key(Gdk.KEY_Home if initial == 0 else Gdk.KEY_End)
            came_from = initial
            path = [initial]
            for _ in range(len(text)+2):
                point = move(layout, raw, stops, came_from, direction)
                key(Gdk.KEY_Right if direction > 0 else Gdk.KEY_Left, shift=True)
                if point != initial:
                    start, end = sorted((initial, point))
                    check(raw[start:end], (name, path, point, 'Shift'))
                if point == came_from:
                    if point == initial:
                        # Empty selection at a paragraph edge. An inserted ASCII
                        # character exposes the exact logical byte position.
                        key('z')
                        key('a', ctrl=True)
                        check(raw[:point]+b'z'+raw[point:], (name, path, 'edge'))
                        paste(text)
                    break
                assert point not in path, (name, path, point)
                path.append(point)
                came_from = point
            else:
                raise AssertionError(('Unbounded cursor walk', name))
            paths.append(path)
        if name == 'English RLO':
            assert paths == [[0, 1, 6, 5, 10, 11], [11, 10, 5, 6, 7, 0]], paths
        if name == 'reverse paragraph':
            assert paths == [[0], [14], [0, 4, 10, 14], [14, 10, 4, 0]], paths
        print(name, paths, flush=True)

    try:
        window = desktop.wait(lambda: alive() and desktop.window_id(d))
        pump(.09)
        target = GdkX11.X11Window.foreign_new_for_display(display, window)
        assert target
        desktop.wait(lambda: alive() and target.is_viewable())
        x.XSetInputFocus(d.d, window, 1, 0)
        d.sync(d.d, 0)
        pump(.10)
        print('Pango', Pango.version_string(), 'ICU', boundary_oracle.version)
        # This byte-position difference was measured before the new consumer.
        paste(OVERRIDE)
        verify_caret_pixels()
        key(Gdk.KEY_Home)
        key(Gdk.KEY_Right)
        key(Gdk.KEY_Right, shift=True)
        got = read_selection()
        expected = OVERRIDE.encode()[1:6]
        if baseline:
            assert got == OVERRIDE.encode()[1:4] and got != expected
            print('R30-Q reproduced logical-only selection', got.hex(),
                  'expected strong visual selection', expected.hex())
        else:
            assert got == expected, (got, expected)
            checks += 1
            key('z')
            key('a', ctrl=True)
            check(b'az'+OVERRIDE.encode()[6:], 'replacement across visual jump')
            cross_toolkit()
            geometry()
            for case in CASES:
                walk(*case)
            assert edge == 2*len(CASES)+2
            print('PASS', len(CASES), 'text cases,', checks,
                  'exact clipboard checks,', edge, 'edge moves,', skipped,
                  'Pango interior grapheme stops skipped')
        key('q', ctrl=True)
        out, err = process.communicate(timeout=5)
        assert process.returncode == 0 and not out and not err, (process.returncode, out, err)
        desktop.wait(lambda: not desktop.window_id(d))
    finally:
        if process.poll() is None:
            process.kill()
            process.wait(timeout=5)
        boundary_oracle.close()
        d.close(d.d)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('executable', type=Path)
    args = parser.parse_args()
    # Use the exact R30-Q Xorg setup, private Xauthority and teardown.
    desktop.exercise = exercise
    desktop.main(args.executable, args.baseline)
