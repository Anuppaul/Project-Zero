# R30-C-X — Native base-first marks and mirrored glyph selection

Linux x86-64 SysV, Unicode 15.1, one supplied paragraph. Literal
native machine instructions, no assembler/compiler or Unicode library
in delivered runtime. Host Python packs immutable category data,
applies fixups and tests. Three genuine RX entries (109 total; 20
frozen + 78 additional RX + 11 R), previous 106 byte-preserved.

| ID | ABI |
|---|---|
| 201 | `decision(pinned_bidi_asset, scalar_u64, resolved_level_u64) -> int64` |
| 202 | `display(scalars_u32le, count, pinned_asset, descriptor, output, capacity) -> int64` |
| 203 | `text_display(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

201 validates scalar and level (0–126), returns candidate scalar in
low 32 bits and flags in high 32 bits, or negative errno. Flags:
1 = General_Category M (Mn/Mc/Me); 2 = eligible base category L/N/P/S;
4 = mapped mirror candidate; 8 = font-specific mirror required, no
Unicode mapping. Bits 4 and 8 are mutually exclusive; both are zero
unless level odd and Bidi_Mirrored Yes. An absent mapping is not
silently treated as proof of a mirrored glyph. No change of original
logical character. The font layer must honor the flags and decide
actual glyph IDs/metrics; it must not mirror a mapped candidate twice.

202 uses the exact R30-C-W scalar endpoints descriptor. It calls the
existing validated L1/L2 stage; count/capacity <= 1024. The selected
L3 renderer policy is base-first: logical base in L/N/P/S followed by
retained M characters, same odd final level, same line, and contiguous
descending L2 positions. Reverse that group as a unit so marks follow
their base in original logical mark order. X9 is skipped; no cross-line
or level reversal. Leading marks with no eligible base, marks adjacent
to formatting/separator characters not eligible as bases, and
noncontiguous/different-level marks are left in L2 order. This is
explicitly a bounded scalar-level policy, not grapheme shaping or
font-positioned combining marks. The old L2 maps are not modified;
the new visual-to-logical and inverse maps are published independently.

Each 16-byte record, indexed by original logical position except the
first field, contains:

| Offset | Field |
|---|---|
| 0 | u16 compact visual-to-logical index (65535 unused tail) |
| 2 | u16 inverse logical-to-visual index (65535 X9) |
| 4 | u16 logical line ordinal |
| 6 | u8 final L1 level (255 X9) |
| 7 | u8 decision flags (0 X9) |
| 8 | u32 original scalar |
| 12 | u32 glyph candidate scalar (same as original when no mapping) |

203 derives base from forced LTR/RTL or auto-LTR (modes 0/1/2),
strict UTF-8 <= 1024 bytes, one line. Capacity in 16-byte records.
Null output/zero capacity is validating count query, result original
logical count. Negative errno -22 invalid, -28 too little capacity,
prior native decoding errors propagated. Readable stable inputs and
trusted pinned 28,384-byte property asset required; pointer arithmetic
is checked, no arbitrary pointer probing. Staged maps and decisions
allow valid aliasing, no output on refusal.

The embedded category lookup's 1,793 range starts derive from Unicode
15.1 DerivedGeneralCategory, not a compiled library. The independent
oracle parses UnicodeData separately, including First/Last ranges.
Source/ includes normalized DerivedGeneralCategory (comments stripped)
and complete compressed UnicodeData. Original SHA256 respectively:
760720ac034f96b630a3055879a744e0907184e8aa811e89ba34583a7a487e85
and 2fc713e6a31a87c4850a37fe2caffa4218180fadb5de86b43a143ddb4581fb86.
Unicode license included; BidiMirroring and property provenance from
R30-C-Q. See UAX #9, rules L3, L4 and section 7.

CLI reads mode byte + UTF-8, returns records; exit 1 usage, 2 refusal,
3 I/O. Native SDK links and core inspects executable.

```sh
printf '\001\327\220\326\260(' | ./r30cx/fixtures/bidi-display | od -An -tx1
sh r30cx/verify.sh
```

The official Unicode bidi corpus supplies L1/L2 levels/order only:
new L3/L4 decisions compared to the independent renderer policy
and UCD oracle, not claimed as official L3/L4 conformance.
Actual font-specific mirroring, GPOS mark attachment, contextual RTL
shaping, editing, full P1, Wayland, IME, accessibility and production
acceptance remain open. Expanded SDK full gates remain 1/14.
