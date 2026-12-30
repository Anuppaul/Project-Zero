# English and Bengali shaping and raster ABI

These Linux x86-64 System V callables use immutable trusted catalog payloads. All integer lengths, capacities and return values use 64 bits. Callers supply mapped spans, separate buffers and a normal process stack. Catalog assets must match their exact SHA-256 in the inventory. Runtime header and extent checks alone cannot authenticate untrusted font data.

## ID 290 · document

`document(text, utf8_bytes, descriptor, 32, output, record_capacity)` returns the glyph count, or a negative error. A null text pointer is accepted with zero input length. Use null output and zero capacity to query. Supply at most 1,024 input bytes and 3,072 output records. The descriptor holds four little-endian u64 values in order, the pointer and length of ID 177 (387,272 bytes), followed by the pointer and length of ID 133 (15,656 bytes). Each 24-byte little-endian output record has the following fields.

| Offset | Type | Meaning |
|---:|---|---|
| 0 | u32 | Glyph in the shared 955-slot namespace, or 0xffffffff for LF |
| 4 | i32 | Horizontal advance in font units |
| 8, 12 | i32 | Horizontal and vertical offsets, positive Y upward |
| 16, 20 | u32 | Original UTF-8 start and exclusive end, in bytes |

Shaping groups can span multiple graphemes. Several glyphs may share the same range. Keep cursor and edit operations on the original text. Use ID 135 for grapheme boundaries. The primary font applies cross-cluster advance adjustments and preserves the absolute positions of attached marks. Latin fallback keeps the pinned R30-CP policy, pair kerning and canonical aliases, with optional Latin ligatures disabled.

The tested Bengali grammar consists of the 349 single and conjunct bases in the pinned consonant directory, optional reph, optional ya-phala, and 57 endings. These comprise no mark, terminal virama, three standalone nasal or visarga signs, 13 vowel signs, and each of those vowel signs with one of the three signs. The five canonical Bengali pairs are recognized within the cluster. The tests also cover ya-phala following 11 independent vowels and the ra + ZWJ + virama + ya spelling. The pinned font and HarfBuzz comparison distinguish some decomposed nukta spellings before ya and below-base vowels. This API preserves those differences and never modifies input bytes. Unsupported combinations can return -95. The profile does not guarantee arbitrary conjuncts, joiner sequences, fallback fonts, or paragraph layout. Malformed UTF-8 and insufficient capacity fail without a partial document.

## IDs 291 and 292 · atlas and raster

ID 291 is a 447,073-byte read-only PZBMA032 atlas at 32 pixels per em. All populated ID 178 slots retain their original masks and offsets. The extension populates 30 previously unused slots, including one empty glyph. The first 16 bytes contain the magic, slot count and pixel size. Each subsequent 16-byte slot contains a u32 payload offset, u16 width and height, i16 left and top bearings and a u32 coverage length. An offset of zero denotes an unavailable slot.

`raster(canvas, pixel_count, descriptor, 48, records, record_count)` draws a single line and returns its cumulative advance in font units. Split documents on LF first. The descriptor is six u32 values (width, height, origin X, baseline Y, color 0x00RRGGBB, opacity 0 to 256) followed by three u64 values (ID 291 pointer, byte count, zero). The canvas uses four bytes per pixel, little-endian 0x00RRGGBB. Supply exactly width times height pixels. Bounds, atlas extent and run validity are checked before painting. Clip or wrap long lines separately. Use ID 292 with ID 291, retaining the old 182/178 pair for previous clients.

## Static command-line clients

Both process one UTF-8 input stream up to EOF and exit 1 on invalid input. Use printf to avoid adding a line break. Standard output is binary. The shape client returns packed records. The ink client renders one line to a top-down 960 by 96 BMP on a cream background. An empty line produces a blank bitmap. An LF, a line that overflows the canvas, or unsupported input is refused before output. Neither executable needs an installed font, Python, a dynamic loader, or a display.
