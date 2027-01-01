"""External verification of the linked resident, package, fixtures and saved QMP frames."""
from hashlib import sha256
from PIL import Image
from access44 import profile, HERE, MAGIC, WINDOW, QUANTUM
from issue44 import release
from reader44 import program
from fixture44 import river
from components43h import dest, text
import components43u


def verify():
    with profile():
        image, labels, size = components43u.build(131072)
    dispatch = labels['j_dispatch']
    for i, command in enumerate((55, 56)):
        p = dispatch + 13*i
        assert text(image, p, 7) == bytes.fromhex('83bdd8000000') + bytes([command])
        assert dest(image, p+7, '0f84') == labels['file_pick']
    for hook, handler in [('j_page_in', 'file_capture'), ('j_park', 'file_complete'),
                          ('j_unmount', 'file_drop')]:
        assert dest(image, labels[hook], 'e8') == labels[handler]
    client = labels['file_client']
    routes = [p for p in range(labels['ui_dispatch'], labels['ui_clock'])
              if text(image, p, 2) == b'\x0f\x84' and dest(image, p, '0f84') == client]
    assert len(routes) == 1
    assert text(image, client, 8) == bytes.fromhex('49817e58') + MAGIC.to_bytes(4, 'little')
    assert dest(image, client+8, '0f85') == labels['ui_clock']
    assert b'O Browser  V Revoke' in text(image, labels['desktop_code'], size)
    print('PASS linked picker, revoke, stage, completion, unmount, read extension and clock fallback')

    pkg = release()[1]['browser.pzapp']
    code = program()
    assert len(pkg) == 74240 and pkg[256:256+len(code)] == code
    raw, rows = river()
    assert b'river.html' not in pkg and raw[:128] not in pkg
    print('PASS signed package', len(pkg), 'native payload', len(code), sha256(pkg).hexdigest())
    log = (HERE/'verified.log').read_text().splitlines()
    assert f'SOURCE river.html {len(raw)} {len(rows)} {sha256(raw).hexdigest()}' in log
    checks = {x[1]: x for x in map(str.split, log) if x and x[0] == 'MATCH'}
    assert len(checks) == 8
    assert sum(int(x[-1]) for x in checks.values()) == 1280000
    for name, x in checks.items():
        assert 0 < int(x[4])-int(x[3]) <= 48
        off = int(x[8])
        assert 0 < off <= int(x[9]) == len(raw)
        if name == 'end':
            assert off == len(raw) and int(x[6]) == len(rows)-5
            assert int(x[11]) == (off+QUANTUM-1)//QUANTUM
            assert int(x[13]) == (off+WINDOW-1)//WINDOW
    assert int(checks['browser'][8]) == QUANTUM
    print('PASS disk fixture and eight recorded viewport checks')

    def screens(filename):
        return {x[1]: x[4] for x in map(str.split, (HERE/filename).read_text().splitlines())
                if x and x[0] == 'SCREEN'}
    screens_main = screens('verified.log')
    replay = screens('open.log')
    assert screens_main['browser'] == screens_main['rewind'] == screens_main['reopened']
    for view, key in [('browser', 'opening'), ('page2', 'pgdn'), ('end', 'end'), ('browser', 'home')]:
        assert screens_main[view] == replay[key]
    for name in ('files', 'browser', 'page2', 'end', 'revoked'):
        expected = (screens('guards.log') if name == 'revoked' else screens_main)[name]
        with Image.open(HERE/(name+'.png')) as im:
            assert im.size == (1280, 960)
            assert sha256(im.convert('RGB').tobytes()).hexdigest() == expected
    print('PASS five QMP PNGs match recorded RGB digests, four separate owner replay frames match')


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    verify()
