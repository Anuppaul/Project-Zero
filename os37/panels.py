"""Fixed drawing records for the manager. Dynamic content is supplied by the guest."""
import struct
NAVY=0x102138
PANEL=0x1b324a
INK=0xeaf4f8
MUTED=0xabc3d9
MINT=0x70e6c6
BLUE=0x254966
ACTIVE=0x22665e
WARN=0xffc782
DARK=0x0a192c
def row(x,y,w,h,bg,fg,text='',large=False):
    assert len(text)<=48
    return struct.pack('<4H2I48s',x,y,w,h,bg,fg|(int(large)<<24),text.encode())
TITLES=['','Launcher','Files','Search','Notifications','Tasks','New file','New folder','Rename','Edit file','Delete item']
HINTS=['','Enter open   Up Down select   Esc desktop','N file  D folder  R rename  Del remove  Back up','Type to filter   Enter open   Back erase','Enter dismiss   Del clear all','Enter focus   Del close   Esc desktop','Enter create   Esc cancel','Enter create   Esc cancel','Enter rename   Esc cancel','Enter save   Back erase   Esc cancel','Enter confirm   Esc cancel']
def panel(mode):
    r=[row(0,0,640,30,DARK,MINT,'ZERO'),row(58,3,68,24,BLUE,INK,'F1 Menu'),
       row(130,3,74,24,BLUE,INK,'F9 Files'),row(208,3,76,24,BLUE,INK,'F10 Find'),
       row(288,3,88,24,BLUE,INK,'F11 Inbox'),row(380,3,86,24,BLUE,INK,'Tab Tasks'),
       row(471,3,165,24,PANEL,MINT,'No active window')]
    if mode:
        r.extend([row(40,56,568,392,0x07111e,0),row(34,50,568,392,0x426079,0),
                  row(35,51,566,390,PANEL,0),row(35,51,144,390,0x12283f,0),
                  row(44,66,128,44,0x12283f,MINT,'DESK',True)])
        for i,s in enumerate(['Launcher','Files','Search','Inbox','Tasks'],1):
            on=mode==i or mode>5 and i==2
            r.append(row(44,116+39*(i-1),126,34,ACTIVE if on else 0x12283f,INK if on else MUTED,s))
        r.extend([row(44,375,125,22,0x12283f,MINT,'PROJECT ZERO'),row(44,399,125,22,0x12283f,MUTED,'Native  R37'),
                  row(194,64,384,42,PANEL,INK,TITLES[mode],True),
                  row(198,111,382,29,DARK,MINT),
                  row(194,398,400,32,PANEL,MUTED,HINTS[mode])])
        assert len(r)==22
        for i in range(6):r.append(row(198,151+35*i,382,31,PANEL,INK))
        r.extend([row(198,369,382,24,PANEL,WARN),row(35,51,4,390,MINT,0),
                  row(198,360,382,1,0x32516c,0),row(44,333,125,1,0x32516c,0)])
    return b''.join(r).ljust(2048,b'\0')
