# R30-D-C native forms

![Actual dummy Xorg capture](preview.png)

Run `sh r30dc/verify.sh` at the repository root in an isolated Linux AMD64 lab with the [R30-D-B prerequisites](../r30db/README.md). This starts temporary authenticated Xorg servers with TCP enabled for loopback testing. The window uses the existing FD 3 connected X stream and exactly 16 authorization bytes from stdin. The [test](gui_test.py) handles setup and teardown. Python handles external layout, relocation, native SDK requests and testing. Runtime logic uses literal x86-64 bytes, static catalog code and pinned font data.

## SysV ABI v1

All returns are signed 64-bit. Use valid, stable mapped spans, trusted catalog assets and a writable destination. The label routine uses 18 KiB scratch plus nested native calls. Supply a normal process stack.

| ID | Arguments | Contract |
|---|---|---|
| 213 | u32 enabled bits, current index, direction | Cycle set bits in 0..31, forward 0 or reverse 1. Current must be enabled. Returns next index or -22. |
| 214 | palette pointer, u32 choice, output pointer, u64 output words | Two consecutive banks of eight 0x00RRGGBB words. Copy bank 0 or 1 after checking all eight selected colors. Exact output length 8. Overlap supported. Returns 8 or -22. |
| 215 | pixels, u64 pixel count, raster command, UTF-8 pointer, u64 byte length, shape context | Single line, 1..256 bytes, no LF. Composes 181 and 182. Returns raster result or negative error, including -28 for an oversized run. |
| 216 | u32 keysym, modifier state, role | Input role 0 delegates ordinary keys to 185. Action role 1 consumes Return, keypad Enter or Space as -3 and ignores other ordinary keys with zero. Tab returns -1, Shift+Tab and ISO Left Tab return -2. Invalid role returns -22. Check these tags before decoding the packed editor action. |

215 uses the [R30-C-P](../r30cp/README.md) pinned assets. The 32-byte shape context contains pointer/length pairs for 177 and 133. The 48-byte raster command contains six u32 fields (width, height, x, baseline, ink, opacity), followed by the atlas pointer for 178, its u64 length and a zero u64. Use opacity 256 for full coverage. Color slots are background, panel, field, ink, accent, selection, action and muted text.

## Window behavior

Tab order is editor, Select all, Theme. Shift+Tab reverses it. The underline identifies the focus target. Return or Space activates a focused action. The example activates pointer actions on primary press. Select all uses the final segmented position, preserving mixed UTF-8 boundaries. Tab back into the field to replace a selection. The editor reuses 184 and R30-C-P multiline, selection and viewport handling. It reads the initial X keymap and accepts supported Bengali Unicode keysyms. This is a single-field example with two actions, a fixed 640 by 384 design and nearest-neighbor surface resize through 768 per axis. Full IME support, universal shaping, arbitrary form layout and general pointer capture remain outside this test.
