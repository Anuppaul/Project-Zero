# Native SDK GUI primitives ABI v1

Linux x86-64 SysV, all RX, alignment 16. Packed rectangle is an unsigned
64-bit value whose little-endian bytes are `<hhHH`: signed 16-bit x/y and
unsigned 16-bit width/height. No allocations or system calls in these
three functions. Only caller-saved registers are changed.

| ID | Entry | Contract |
|---|---|---|
| 107 | `i32 rect_hit(u64 rect, i32 x, i32 y)` | 1 inside half-open [x,x+w) × [y,y+h), else 0. Zero dimension always misses. No signed overflow, including extreme i32 points. |
| 108 | `i32 x11_fill_rect(void *out, u32 drawable, u32 gc, u64 rect)` | Write exactly 20 bytes of little-endian X11 PolyFillRectangle request (opcode 70, length 5), return 20; null out returns -22. The caller supplies a stable writable 20-byte mapped span. Does not validate server resource IDs, negotiate X11 or submit the request. |
| 109 | `i32 toggle(u32 state, u32 hit, u32 button)` | State/hit must be 0 or 1, else -22. Left button 1 toggles only on hit; all other button values preserve state. Pure return value, no hidden storage. |

The drawing primitive is an X11 wire-record builder, not a general renderer.
Zero-size rectangles are encoded as supplied. No pointer authorization,
GUI toolkit, font shaping, compositor, native Wayland or accessibility claim.

## Signal Panel

Native 360×220 X11 window. Two independent toggles at [200,300) ×
[55,95) and [200,300) × [115,155); left-click changes their state, other
buttons do not. Close: [20,120) × [175,207). Exposure redraw preserves state;
state starts off on each invocation. No persistence, network authority beyond
the explicitly granted display, implicit export or file creation.

Transport convention reused from R24-D: exact one argument `fd` (connected,
authorized X11 stream on inherited FD 3) or absolute Unix display socket
path (up to 107 bytes). Stdin exact 16-byte MIT-MAGIC-COOKIE-1 followed by EOF,
or empty EOF for an explicitly authorized no-auth connection. Trust the
display; never disable authentication for an untrusted network. Exit 0 on
close/destroy; 1 on usage/auth length; 3 on I/O/setup/protocol failure.
Bounded setup and fixed 32-byte events; trusted responsive X11 server, no
general hostile-server protection or indefinite-wait prevention.
Physical Unix-socket positive path, desktop WM, keyboard-only, Wayland and
accessibility verification remain open.
