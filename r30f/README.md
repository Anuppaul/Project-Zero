# R30-F · Responsive preferences

![Two columns at 560 pixels](preview.png)
![One column at 320 pixels after input](compact.png)

Run `sh r30f/verify.sh` at the repository root. Use the Linux x86-64 Xorg dummy lab from R30-E with Xlib, XTest, Python 3, dbus-daemon, dbus-send, libdbus-1, /usr/libexec/at-spi2-registryd and libatspi.so.0. The verifier rebuilds the fixtures, reruns prior controls, compares the catalog and screenshots and tests a live accessible tree.

## Candidate ABI v1

System V AMD64, unsigned 32-bit scalar inputs, signed 64-bit return. Errors return -22. Provide writable storage for the entire rectangle.

| ID | Arguments in order | Result |
|---|---|---|
| 222 | width 240–768, height 320–768, index 0–3, rect pointer | Writes x, y, width and height as four u32 values. Returns 1 column below 400, 2 below 704 or 4 otherwise. |
| 223 | index, columns (1, 2 or 4), direction (0 left, 1 right, 2 up, 3 down) | Next index, holding at an edge |
| 224 | checked mask 0–15, focus index, node index | AT-SPI state bits for the checkbox |

The window reuses 213 for traversal. Tab and Shift+Tab cycle through the four controls. Arrows follow the grid. Click, Enter, Space and AT-SPI action zero toggle controls. Reflow keeps control identities stable.

The executable expects a connected X11 stream on FD 3, a 16-byte X cookie on stdin and a dedicated authenticated and registered D-Bus connection on FD 4. The external harness starts an isolated loopback nonce bus and the registry. It supplies those connections. Machine code in the ELF runs the window, handles the AT-SPI protocol and emits changes. Python is used for layout, tests and lab setup only. See the [scope and evidence](../research/R30-F.md).
