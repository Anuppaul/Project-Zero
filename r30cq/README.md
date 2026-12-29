# R30-C-Q — Unicode 15.1 bidi properties and paragraph level

Bounded direct-machine-code subgate, Linux x86-64 SysV. No assembler,
compiler, interpreter or Unicode library in the delivered runtime.
Python only packs pinned data and literal bytes, applies relative
fixups, and verifies; the existing native SDK links the executable.

| ID | Kind | Contract |
| --- | --- | --- |
| 186 | R | Unicode 15.1 packed property data, 28,384 bytes, 1,773 run starts |
| 187 | RX | `property(asset, asset_bytes, scalar) -> int64` |
| 188 | RX | `paragraph(text, byte_count, asset, asset_bytes, mode, reserved=0) -> int64` |

Property result: bits 0–4 class (in order L R AL EN ES ET AN CS NSM
BN B S WS ON LRE LRO RLE RLO PDF LRI RLI FSI PDI); bit 5 Bidi_Mirrored;
bits 6–7 bracket type (0 none, 1 open, 2 close); bits 8–28 paired
bracket scalar + 1 (0 absent); bits 29–49 mirror glyph scalar + 1
(0 absent). Remaining bits zero. Asset identity is pinned by catalog
SHA-256; native lookup checks header, length, bounds, and the selected
record's reserved word/class, not arbitrary untrusted table integrity.
Callers must pass readable spans, immutable trusted data, and valid
pointers. Non-scalars rejected with -22.

Paragraph mode: 0 forced LTR, 1 forced RTL, 2 auto-LTR per P2/P3.
It scans strict UTF-8 up to 1,024 bytes, including past the first strong
character, ignores all content of nested isolates through matching
PDI or end, and accepts B only as the final scalar. An empty or
strong-free automatic paragraph gives 0. A single supplied paragraph
is required; multi-paragraph segmentation (general P1) is not claimed.
Malformed input, invalid mode/reserved, oversized span or internally
occurring B is rejected; decoder errors are propagated. No writes to
caller storage. The CLI reads one mode byte followed by UTF-8, writes
one binary level byte; exit 1 usage, 2 refused, 3 I/O failure.

```sh
printf '\002\327\220' | ./r30cq/fixtures/bidi-paragraph | od -An -tu1
sh r30cq/verify.sh
```

Source data: Unicode 15.1.0 DerivedBidiClass (including @missing),
DerivedBinaryProperties Bidi_Mirrored, BidiBrackets, BidiMirroring and
BidiCharacterTest fields 0–2. Original file SHA-256 and normalization
are in source/provenance.json; normalized data is included. Unicode
license included. Official test scope excludes P1; fields 3–4 are
**not tested** in this milestone.

Evidence: [components.json](components.json), [checksums](SHA256SUMS).
94 genuine entries (20 frozen + 63 expansion RX + 11 expansion R);
prior 91 preserved. Full UAX #9 explicit levels, weak/neutral/bracket
resolution, reordering, mirroring application, RTL glyph shaping,
visual editing, IME, Wayland and accessibility remain open. No
production, physical, frozen release or expanded full-gate promotion.
