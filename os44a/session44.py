"""External QEMU runner for an owner's HTML directory and selected key events."""
import argparse
from pathlib import Path
from browser44 import book, directory, lab
from vm44 import (machine, rig, install, launch, frame, keypress, page_state,
                  close, catalog, sha)

KEYS = ('up','down','home','end','pgup','pgdn','n','ret','backspace')


def exercise(x, pa):
    def press(key, expected):
        ms = keypress(x,pa,key)
        state = page_state(x,pa)
        assert state[:6] == expected, (key,expected,state)
        print('INPUT',key,*state,ms)

    original = frame(x,'alt_index')
    press('backspace',(1,0,0,5,0,0))
    for n in range(1,5):
        press('n',(1,0,n+1,5,0,0))
        if n < 4:
            # malformed, output exhaustion, truncated UTF-8
            press('ret',(1,0,n+1,5,0,2))
            assert frame(x,'restore_'+str(n)) != original
    press('ret',(2,0,0,2,1,0))
    rows = {2:2,3:3}
    for count in range(2,19):
        doc = 2 if count%2 == 0 else 3
        press('n',(doc,0,2,rows[doc],min(count-1,16),0))
        press('ret',(5-doc,0,0,rows[5-doc],min(count,16),0))
    press('n',(3,0,2,3,16,0))
    press('n',(3,0,3,3,16,0))
    history = x.g.memory(pa[4]+0x300,16*12)
    press('ret',(3,0,3,3,16,2))
    assert x.g.memory(pa[4]+0x300,16*12) == history
    print('PASS failed navigation at capacity preserved all 16 history records')
    for count in range(16,0,-1):
        doc = 2 if count%2 == 0 else 3
        press('backspace',(doc,0,2,rows[doc],count-1,0))
    press('backspace',(3,0,2,3,0,0))
    frame(x,'history_floor')
    print('PASS rejected three unreadable destinations, restored prior page and focus, '
          '18 visits, 16 retained entries, history floor')


def run(data, keys, dest, check=False):
    with machine(data) as (m, pkg, medium):
        oracle = lab.Oracle(m.raw)
        with rig.live(m) as x:
            install(x,oracle,pkg)
            pa = launch(x,pkg)
            if check:
                exercise(x,pa)
            else:
                for i,key in enumerate([None]+keys):
                    if key:
                        keypress(x,pa,key)
                    print('PAGE',*page_state(x,pa))
                    name = f'{i:03d}_'+(key or 'start')
                    frame(x,name,dest/(name+'.png'))
            close(x)
            catalog(x,oracle)
        assert (m.path/'nv.img').read_bytes() == medium
        assert lab.m.nv(m.state) == oracle.digest()
        print('PASS custom package, medium unchanged, catalog NV verified', sha(pkg))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('enable assertions')
    ap = argparse.ArgumentParser()
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--pages',type=Path)
    ap.add_argument('--capture',type=Path)
    ap.add_argument('keys',nargs='*')
    args = ap.parse_args()
    if args.check:
        if args.pages or args.capture or args.keys:
            ap.error('--check runs a fixed independent book')
        data = directory({
            'index.html': b'<h1>Another book</h1><a href="bad.html">Incomplete</a>'
                          b'<a href="big.html">Too long</a><a href="cut.html">Encoding</a>'
                          b'<a href="a.html">Continue</a>',
            'a.html': b'<p>Page A</p><a href="b.html">Next</a>',
            'b.html': b'<p>Page B</p><a href="a.html">Next</a><a href="bad.html">Error</a>',
            'bad.html': b'<h1>Unfinished',
            'big.html': b'word<br>'*49,
            'cut.html': b'cut \xe0\xa7'})
    else:
        if not args.pages or not args.capture or any(k not in KEYS for k in args.keys):
            ap.error('provide --pages DIR --capture NEWDIR and keys from '+', '.join(KEYS))
        data = book(args.pages)
        args.capture.mkdir()
    run(data,args.keys,args.capture,args.check)
