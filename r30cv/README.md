# R30-C-V — Native N1/N2, I1/I2 and single-line L1

Bounded Linux x86-64 SysV Unicode 15.1 neutral and implicit level
resolution plus single-line L1 adjustment. Literal machine bytes;
Python only packs/relocates and verifies. Existing native SDK links
the executable. 104 genuine entries, all prior 102 preserved.

| ID | Kind | ABI |
| --- | --- | --- |
| 197 | RX | `levels(scalars_u32le, count, pinned_asset, paragraph_level, output, capacity) -> int64` |
| 198 | RX | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

Input scalars are little-endian u32, strictly valid Unicode scalars.
Immutable trusted asset is the pinned 28,384-byte Unicode 15.1
property table. Prior native BD16/N0 component revalidates every
scalar and constructs X/W/N0 records. Count and UTF-8 length
bounded to 1,024; paragraph level 0/1, mode 0 LTR/1 RTL/2 auto.
Capacity is in 32-byte records, maximum 1,024. Null output + zero
capacity queries count while validating. Inputs must be readable,
output writable; pointer arithmetic checked; valid input/output
aliasing is supported. B is accepted only terminal. Output is
written only after all validation/resolution completes. Result
count or negative errno: invalid -22, insufficient capacity -28,
UTF-8 errors propagated.

One 32-byte little-endian record per original logical scalar:
- bytes 0–23: unchanged R30-C-U X/W/N0 record (includes scalar);
- byte 24: N1/N2 resolved type (L/R/EN/AN; 255 removed);
- byte 25: implicit embedding level (0–126; 255 removed);
- byte 26: final single-line L1-adjusted level (0–126; 255 removed);
- bytes 27–31: all zero.

N1 treats EN/AN as R for adjacent neutral direction; N2 resolves
conflicting boundaries in the embedding direction. Traversal follows
X10 links, so neutral runs can bridge isolates within one sequence.
I1/I2 use the original explicit level parity and N1/N2 type.
L1 is an independent backward pass using original classes: B/S
and their preceding contiguous WS/isolate formatting, and trailing
WS/isolate formatting, reset to paragraph level; X9 removed records
are skipped. This API treats the supplied paragraph as one line,
matching the official Unicode conformance corpus. Byte 25 preserves
pre-L1 levels for future arbitrary line-boundary adjustment.

CLI consumes mode byte + UTF-8 and returns packed records.
Exit 1 usage, 2 refused, 3 I/O error.

```sh
printf '\002A(\327\220)B' | ./r30cv/fixtures/bidi-levels | od -An -tu1
sh r30cv/verify.sh
```

Independent list/group oracle for N1/N2 and parity table for I1/I2,
plus previous external L1 reference. Every official Unicode 15.1
BidiCharacterTest and enabled BidiTest mode from R30-C-R is compared
against actual native final-level bytes, including X9 removal.
The official corpus has single-line paragraph scope and does not
exercise a line-breaking interface; reordering fields are not yet
tested here. [Results](components.json).

Native arbitrary line-boundary L1, L2/L3/L4, full P1, RTL glyph
shaping/rendering/editing, IME, Wayland and accessibility remain
open. No frozen release or production gate promotion.
