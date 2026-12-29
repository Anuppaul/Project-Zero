# R30-C-T — Native W1–W7 weak bidirectional type resolution

Bounded Linux x86-64 SysV Unicode 15.1 W1–W7 subgate. Literal
machine bytes; Python only packs/relocates and verifies. Existing
native SDK links the executable. 100 genuine catalog entries; all
98 prior entries preserved.

| ID | Kind | ABI |
| --- | --- | --- |
| 193 | RX | `weak(explicit_records, count, paragraph_level, output, capacity, reserved=0) -> int64` |
| 194 | RX | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

The input is R30-C-R's 4-byte X1–X9 logical-scalar record array.
The earlier native X10 component revalidates each explicit record
and builds the sequence graph. The UTF-8 wrapper uses the pinned
28,384-byte read-only Unicode data, previous strict decoder and
paragraph resolution. Count and UTF-8 bytes bounded to 1,024;
paragraph level 0/1, mode 0 LTR/1 RTL/2 auto. Capacity is in
16-byte records, max 1,024. Null output + zero capacity queries
count while validating. Readable inputs and writable output
required; span arithmetic checked; valid input/output aliasing
allowed. B accepted only terminal. Output is staged until all
validation completes. Result count or negative errno: invalid
-22, insufficient capacity -28, UTF-8 errors propagated.

One 16-byte little-endian record per original scalar:
- bytes 0–3: unchanged R30-C-R explicit record;
- bytes 4–11: unchanged R30-C-S sequence graph record;
- byte 12: weak-resolved bidi type (255 removed);
- bytes 13–15: zero.

W1 propagates current prior type to NSM, maps isolate/PDI predecessor
to ON, and uses sos at sequence start. W2 tracks the pre-W3 last
strong type, so EN after AL becomes AN before AL becomes R. W4
handles single compatible separators; W5 uses forward and reverse
EN propagation across contiguous ET groups; W6 maps remaining
separators/terminators to ON; W7 converts EN with preceding L.
Each rule is applied in sequence order including isolate bridges
and excluding X9 controls. Combined W2/W3 and W6/W7 passes preserve
the required semantics; total W pass work linear in retained scalar
count (prior FSI resolution remains bounded, potentially quadratic).

CLI reads a mode byte + UTF-8 and writes binary records. Exit 1
usage, 2 refused, 3 I/O error.

```sh
printf '\0011+2' | ./r30ct/fixtures/bidi-weak | od -An -tu1
sh r30ct/verify.sh
```

Independent list oracle against every official Unicode 15.1
CharacterTest and enabled BidiTest input from R30-C-R; official
X9 masks checked. Official files do not give intermediate W types.
For the subset with only L/R/EN/AN retained types and excluding
original L1-sensitive whitespace/isolate classes, an external
test-only I1/I2 calculation additionally matches official final
levels. This is not a native I1/I2 implementation nor full conformance.
[Results](components.json). N0–N2, I1–I2, L1–L4, full P1,
RTL visual shaping/editing, IME, Wayland and accessibility remain
open. No frozen release or production gate promotion.
