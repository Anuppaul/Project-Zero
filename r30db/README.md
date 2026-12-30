# R30-D-B interactive charts

Run `sh r30db/verify.sh` from the repository root in an isolated Linux x86-64 lab with Python 3, Xorg dummy driver, Xlib and XTest. The harness starts an authenticated temporary Xorg server using TCP and connects over loopback. Use a network-isolated test environment. Python handles layout, SDK requests and external tests. The two delivered ELF consumers use direct instruction bytes and native SDK components. No runtime Python or Xlib.

## SysV v1

* 211 selects a sample. Five u32 arguments are sample count 1..256, current zero-based index, width from count through 1024, operation and x. Operation 0 keeps the index, 1 maps x in [0,width) to floor(x*count/width), 2/3 step left/right with saturation and 4/5 select first/last. Supply zero x except for operation 1. Returns i64 index or -22.
* 212 takes a writable RGBX pointer, u64 pixel count, u32 descriptor pointer and u64 descriptor word count. The descriptor contains width, height, count, maximum, mode, selected index, normal and selected 0x00RRGGBB colors followed by exactly count u32 samples in [0,maximum]. Maximum is positive. Width and count follow 211, height is 1..1024. Supply valid stable mapped spans. Returns exact width times height or -22 before drawing. A descriptor snapshot permits overlap.
* Mode 0 fills each sample column group from its y to the baseline inclusive. Zero draws one row. Mode 1 uses the first column of each group and ID 119 DDA segments, with the incoming selected segment and selected point highlighted. The y coordinate is height minus one minus floor(value*(height-1)/maximum). The caller initializes the background.

## Consumers

`fixtures/chart-demo` reads exactly three little-endian u32 fields (mode, operation, x), starting at index 3, and emits a 128 by 64 RGBX frame. `fixtures/chart-window` uses the R30-B connected stream on FD 3 and exactly 16 cookie bytes on stdin. Click to select, Space to switch modes, arrows or Home/End to navigate, right-click or WM close to exit. Keyboard group one and level one are read at startup. Reopen after keymap changes. Windows above 768 on either axis clear until resized. The two examples share one eight-sample dataset. The ABI accepts caller data.

See [evidence and remaining work](../research/R30-D-B.md).
