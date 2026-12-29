# R30-A — Reusable native graphics and animation mathematics

First gate of the expanded SDK; distinct candidate catalog, not a new
production SDK release. The frozen 20-entry SDK and its old selectors and
archives remain unchanged. The new 25-entry catalog contains byte-identical
first 20 entries plus five independently callable RX components.

| ID | ABI v1 (SysV Linux x86-64) | Bytes |
|---|---|---:|
| 115 | mix_rgba(u32 c0, u32 c1, u32 t) -> i64 | 93 |
| 116 | smoothstep_q16(u32 t) -> i64 | 45 |
| 117 | scale_u32(u32 width, u32 value, u32 max) -> i64 | 40 |
| 118 | raster_round(u32 *pixels, u64 count, const u32 cmd[12]) -> i64 | 774 |
| 119 | raster_line(u32 *pixels, u64 count, const u32 cmd[7]) -> i64 | 386 |

All native runtime instructions are literal hex with external data packing
and relative fixups; no compiler, assembler, libc or rendering library.
Five components total 1,338 bytes. Canonical candidate SHA-256:
`a66a71f956f3ecb1b077495b367374504dd223229136456ad1367f27481dd2fa`.

## ABI

All five routines preserve callee-saved registers, use ordinary SysV
calling convention and return a nonnegative value or -EINVAL (-22).
Caller supplies stable, valid mapped buffers and a writable RGBX surface;
numeric checks are not pointer authorization or concurrent-write protection.
Surface uses tightly packed little-endian 0x00RRGGBB, width/height 1..1024,
exact pixel count W*H. Null pointers, invalid dimensions or parameters
refuse before writing. The descriptor is snapshotted, including when it
aliases the destination. No hidden resource acquisition.

* mix_rgba: independently interpolate all four byte channels, floor of
  (c0*(256-t)+c1*t)/256, t=0..256. No gamma correction.
* smoothstep_q16: t=0..65536 inclusive, floor(t*t*(3*65536-2*t)/2^32).
  Exact monotone fixed-point easing including endpoints.
* scale_u32: unsigned floor(width*value/max), 0<=value<=max, max>0,
  full u32 input domain with 64-bit product.
* raster_round: 12 little-endian u32 fields: W,H,x,y,w,h,r,c0,c1,opacity,
  texture,axis. Rectangle must fit entirely in canvas, positive w/h,
  r<=floor(min(w,h)/2), c0/c1 24-bit, opacity=0..256, texture=0..32,
  axis 0 horizontal / 1 vertical / 2 solid. Radius mask uses
  dx=max(r-i,i-(w-1-r),0), dy=max(r-j,j-(h-1-r),0), inside when
  dx²+dy²<=r². Gradient endpoints interpolate over w-1 or h-1; one-pixel
  dimensions use c0. Optional deterministic local checker texture blends
  odd parity pixels toward white. Blend with existing low 24 bits;
  every covered output has top byte zero, even at opacity 0.
  No implicit clipping, antialiasing, GPU, blur kernel or color profile.
* raster_line: seven u32 fields W,H,x0,y0,x1,y1,color. Endpoints in bounds,
  color 24-bit. DDA with n=max(abs(dx),abs(dy)); inclusive steps,
  truncation toward zero for each delta; zero-length line plots one pixel.

## Native example

`fixtures/graphics-demo` is a 5,090-byte SDK-linked executable.
Exactly one little-endian u32 Q16 phase on stdin followed by EOF; no CLI
arguments. Outputs exactly 393,216 bytes (384x256 RGBX). Uses all five new
components and the existing write_all in six bounded chunks. Invalid input
exits 1 without a frame; I/O failure can leave a short frame. It demonstrates
rounded creamy cards, layered translucent (not Gaussian) shadows, gradients,
checker texture, eased progress width, bar chart and line graph.
No live window or refresh scheduling yet; caller selects the phase.
[Native frame preview](preview.png) is an external PNG conversion of the
actual frame at phase 49152, not a runtime image library.

## Evidence

`sh r30a/verify.sh` checks frozen upstream hashes, rebuilds exact binary
components/catalog and native SDK request/executable, then independently
checks 88,290 cases: 10,002 color, 65,539 easing, 10,003 scaling,
1,215 raster, 1,510 line, 12 native frame/input and nine exact legacy
SDK rebuilds. Seven actual native frames match every pixel of a separate
integer reference. Negative geometry/short-count/null-pointer tests require
no modification. Test code uses Python/ctypes only outside native runtime;
mappings transition RW to RX. Existing canonical examples rebuild byte-exact
against the expanded catalog; the separately pinned legacy add64 extension
is unchanged and not part of canonical compatibility.

Current gate is only the bounded raster/math foundation. Full GUI
widgets, typography, live display/animation scheduling, accessibility,
anti-aliased paths, advanced textures, standard library expansion,
remote networking, database, threading and multimedia are open.
No change to production signing, R29-Q rollover or physical desktop
acceptance. See the [expanded SDK plan](../research/SDK-EXPANSION.md).
