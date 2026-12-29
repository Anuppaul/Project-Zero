# R30-C — Native scalar text and fixed-cell font foundation

**Bounded text subgate verified; full R30-C gate remains open.**
36 catalog entries: 20 frozen, 15 added RX routines and one read-only font asset.
All earlier 28 entries retain their original bytes and descriptor order.

| ID | Version-one SysV ABI (return i64 unless noted) | Bytes |
|---|---|---:|
| 123 | utf8_next(ptr, len) | 297 |
| 124 | scalar_offset(ptr, len, index) | 505 |
| 125 | replace(buf, cap, len, start, end, insert_desc) | 947 |
| 126 | selection_copy(ptr, len, start, end, dst, cap) | 761 |
| 127 | glyph_mask(dst, pixel_count, descriptor) | 578 |
| 128 | font_lookup(sorted_u32_keys, count, scalar) | 152 |
| 129 | measure(ptr, len, advance) | 443 |
| 130 | PZFNT001 immutable font data (not executable) | 77,128 |

3,683 bytes of newly authored runtime code, directly expressed as hexadecimal
x86-64 instructions. Python performs offline byte layout, relocation, asset
preparation and testing only. Runtime uses no compiler/assembler, font library,
Python interpreter or dynamic loader. Catalog SHA-256:
`e4d02ac5ab95e5e7ea63e290428c42608519ded0670268c2cbc8af369c8f79cb`.

## ABI boundaries

- 123: decode first strict UTF-8 scalar; return (consumed_bytes << 32) | scalar;
  empty -> 0; malformed/truncated -> -84; invalid arguments -> -22.
- 124: validates whole input and returns byte offset of scalar boundary,
  including end; out of range -> -34.
- 125: replace scalar interval [start,end) in mutable span; insert descriptor is
  two u64 fields (pointer, length). Insert bytes must not overlap buffer capacity.
  Returns new byte length; validates before mutation, -28 for insufficient capacity.
- 126: selection copy of scalar interval, returns copied byte length; overlap
  supported, no write on validation failure.
- 127: 48-byte descriptor consisting of eight u32 (canvas width,height,x,y,
  glyph width,height,RGBX color, opacity 0..256), then u64 mask pointer,length.
  8-bit coverage maps to 0..256; integer channel blending, top byte cleared.
  Mask must not overlap destination, placement must fit, no writes on rejected input.
- 128: sorted unique u32 key array (caller-owned invariant), binary search,
  returns index or -2; count up to 1,048,576, scalar validity checked for nonempty table.
- 129: strict UTF-8 measurement in fixed cells, advance 0..1024; returns width.
- Text byte lengths capped at 65,536. These are mapped-span contracts, not
  arbitrary pointer safety. Invalid encoding returns -84, invalid argument -22.
- 130: header magic PZFNT001, u32 count,width,height,advance then sorted u32
  keys and row-major masks (316 glyphs, 12x20, advance 12). Font source DejaVu
  Sans Mono, see FONT-LICENSE.txt; offline pinned data preparation in
  font_asset.py, source SHA-256 pinned there. No runtime font dependencies.

## Actual native consumers

- `fixtures/text-editor`, 3,163 bytes. Binary stdin: four little-endian u32
  original byte length, scalar start, scalar end, insert byte length, then
  original and insert bytes (each <=1,024), exact EOF. Stdout: three u32
  new length, selected byte length, text width, then edited bytes and selected
  bytes. Exit 1 usage, 2 invalid input, 3 I/O. Selection clipboard is in-process,
  not desktop clipboard ownership.
- `fixtures/text-renderer`, 85,320 bytes. Emits 384x256 little-endian RGBX pixels
  to stdout; code RX, font R-only, stack nonexecutable. Uses prior rounded cards,
  gradients and shadows plus actual readable glyphs and selection highlighting.
  [Native output preview](preview.png).
- SDK-linked native ELF images, inspection by frozen Core; requests in fixtures.
  Run `sh r30c/verify.sh` from repository root (includes prior Xorg lab suite).

## Evidence and limits

1,143,164 new checks/groups: exact full Unicode scalar/surrogate coverage,
random malformed prefixes, scalar boundaries, editing and copy with canaries,
glyph raster oracles, lookup and measure tests, 209 executable editor cases,
three font/renderer cases (98,304 pixels in full-frame comparison), eleven
byte-identical earlier application rebuilds. See components.json for counts.
Font coverage is selected Latin, Greek, Cyrillic and punctuation; unknown glyphs
use replacement. No full Unicode shaping, grapheme or bidi editing, variable
metrics, IME, GUI keyboard navigation or desktop clipboard protocol yet.
No production, physical witness, native Wayland or full SDK gate promotion.
Existing frozen Core/SDK lab acceptance unchanged. Expanded gate count 1/14.
