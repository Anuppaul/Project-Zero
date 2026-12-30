# R30-D-D integrated native controls

![Captured Xorg window with Bengali and English input](preview.png)

From the repository root run `sh r30dd/verify.sh` in the [isolated Linux AMD64 lab](../r30dc/README.md). The harness starts temporary dummy Xorg servers with TCP listening and fresh authentication. Run in a network-isolated environment. The [GUI test](gui_test.py) supplies the native executable with a connected X stream on FD 3 and 16 cookie bytes on stdin. No credentials are in the fixtures.

## Interaction contract

Tab cycles through the editor, Select all, Dark, Highlight, Bar, Line, Sample value and chart. Shift+Tab reverses. The underline identifies focus. Space or Return activates a focused button, checkbox, toggle or radio. The disabled button and the passive progress bar and card never receive focus. Select all retains the selection until editing resumes. The editor accepts the pinned [Bengali and Latin repertoire](../r30cp/README.md).

Click a chart column or use Left, Right, Home and End on the chart to select one of eight samples. The slider edits that sample in the range 0 through 100. The progress bar mirrors its value. Highlight changes the selected chart color. Bar and Line are mutually exclusive. Dark updates the shared palette.

Pointer down captures the hit control. Releasing outside cancels button activation. A slider follows the pointer outside the track and clamps at its ends. Keyboard input is suppressed during capture. A real configure event cancels capture while preserving the current value. The 640 by 544 design scales to surfaces up to 768 per axis. Larger windows clear until resized.

## New SysV x86-64 v1 entries

* 217 takes a signed i32 coordinate, u32 displayed extent (1..65535) and u32 design extent (1..1024). It returns the floor of coordinate times design divided by displayed extent. Below zero it returns zero. At or beyond the far edge it returns the design extent, outside the half-open hit region. Invalid dimensions return -22.
* 218 takes an in-place RGBX surface, u64 pixel count (1..1048576), a pointer to eight u32 palette colors and u64 word count 8. It snapshots the palette, rejects nonzero high color bytes and returns the pixel count or -22. Supply valid stable spans. Palette aliasing is supported. Run it on ID 210 output before painting text or imagery, because matching control colors are replaced anywhere on the target surface. The [reference tests](test.py) specify every replacement.

IDs 209 and 210 supply state and painting. Editor and chart bounds use button records for focus and capture. The window translates their actions to the editor and chart APIs. ID 214 selects the shared bank. ID 215 renders the labels. ID 216 supplies editing and traversal actions. IDs 211 and 212 select and draw chart samples. The executable and the new routines use literal machine bytes, with external Python for packing, relocation, SDK requests and testing.

See [verification and limitations](../research/R30-D-D.md).
