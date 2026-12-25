# R24-D — Inventory Tally
A practical independent GUI built from literal machine bytes and two exact reusable R26-B SDK components, no compiler, assembler or shared application libraries.

![Actual Xorg dummy display screenshot of Inventory Tally](run/screenshot.png)

Count received, packed and rejected inventory independently, +/- one or Shift-click +/- 10,000, reset all, export exact CSV to stdout. Native v2 is a 5,261-byte ELF. A live GUI defect in v1 (reset leaves Rejected unchanged) is retained; the explicit one-byte native patch repairs it. The exact inverse and independent v2 SDK build are verified.

## Run on a trusted X11 desktop (native Unix transport not physically verified)
The application accepts a connected authorized X11 stream as inherited fd 3 (`fixtures/v2.elf fd`), or an explicit absolute Unix display socket path, e.g. `/tmp/.X11-unix/X0` for local display :0. Supply the existing 16-byte X11 MIT-MAGIC-COOKIE-1 through stdin (not argv or stored in the repository), then EOF. Example for a trusted local X11 display :0 with xauth and xxd. Verify the correct display and authorization record first:
```sh
xauth list :0 | awk '$2=="MIT-MAGIC-COOKIE-1"{print $3;exit}' | xxd -r -p |
  ./r24d/fixtures/v2.elf /tmp/.X11-unix/X0 > tally.csv
```
Use a new output path; shell redirection creates/truncates its target before app starts. The app writes only on explicit Export CSV. For environments that grant a connected FD, pipe the same raw cookie to stdin and pass fd 3. No authorization disabling is required or recommended. The native Unix socket creation was blocked in this lab; positive acceptance used an authorized connected TCP stream in a private network namespace. Wayland-native, window-manager and physical Ubuntu validation remain separate.

## Verify
`sh r24d/verify.sh` with Linux x86-64, Python, MCP SDK 1.29.0, Xorg dummy driver/fixed font, Xlib and XTest for **external test harness only**, user/network namespace and chroot support. The harness starts a private loopback-only TCP Xorg with a newly randomized ephemeral Xauthority cookie; no real desktop cookie read or retained. Actual MCP SDK builds, explicitly saves non-executable v1, observes defect under reviewed chroot execution, then native-patches and saves v2 and tests actual GUI clicks, bounds, pixels, redraw, CSV and failure paths. No C comparison. See [ABI](ABI.md), [report](../research/R24-D.md), [cases](run/cases.csv).
