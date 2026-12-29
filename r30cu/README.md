# R30-C-U — Native Unicode bracket pairing and N0 resolution

Bounded Linux x86-64 SysV BD14–BD16/N0 stage with Unicode 15.1
data, literal machine bytes. Python only packs/layouts, relocates
and verifies. Existing native SDK links the executable. 102 genuine
catalog entries; prior 100 preserved.

| ID | Kind | ABI |
| --- | --- | --- |
| 195 | RX | `brackets(scalars_u32le, count, pinned_asset, paragraph_level, output, capacity) -> int64` |
| 196 | RX | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

Scalars are little-endian u32, strictly valid Unicode scalars.
The immutable trusted asset is the 28,384-byte R30-C-Q property table.
Native property lookup and earlier X/W engines compute types and
isolating run sequences. Count and UTF-8 length bounded to 1,024;
paragraph level 0/1, mode 0 LTR/1 RTL/2 auto. Capacity is in
24-byte records, max 1,024. Null output + zero capacity queries
count while still validating. Input spans must be readable and
output writable; pointer span arithmetic checked; input/output
alias allowed for valid spans. B must be terminal. Output staged
until all validation completes; invalid -22, insufficient capacity
-28, decoder errors propagated.

One 24-byte little-endian record per logical scalar:
- bytes 0–15: verbatim R30-C-T explicit, X10 and W1–W7 record;
- bytes 16–19: original Unicode scalar u32;
- bytes 20–21: paired original scalar index u16 (65535 none);
- byte 22: N0-resolved type (255 removed);
- byte 23: flags (1 matched opening, 2 matched closing, 4 bracket
  direction assigned, 8 sequence's pair list discarded due to
  BD16 overflow, 16 following original NSM resolved).

Only current ON characters with paired-bracket property participate.
A 63-entry stack pairs expected closing characters, treating
U+232A and U+3009 as equivalent; a mismatched closer does not
pop unless a deeper match exists. The 64th simultaneous opener
discards even earlier pairs from that isolating run sequence.
Pairs are then processed in ascending opening position; numbers
EN/AN count as R during direction resolution. Unresolved bracket
types stay ON. Immediately following original NSMs in the same
sequence inherit an assigned bracket direction. Original indices
and weak records are retained for subsequent rules. Bounded
interior/preceding scans can be quadratic in the number of
retained scalars; no universal performance claim.

CLI consumes one mode byte plus UTF-8; writes binary records.
Exit 1 usage, 2 refused, 3 I/O error.

```sh
printf '\002A(\327\220)B' | ./r30cu/fixtures/bidi-brackets | od -An -tu1
sh r30cu/verify.sh
```

All 64 opening bracket properties in both paragraph directions
and five strong/number/neutral contexts tested, alongside
canonical equivalents, mismatches, nested isolates, original
NSM, overflow and randomized sequences. Independent list-pair
oracle checked against native output for all 91,707 official
CharacterTest inputs and 770,241 enabled BidiTest mode inputs
(non-bracket representative per class). Official intermediate
N0 types are not provided, but **external test-only** N1/N2,
I1/I2 and L1 applied to the verified N0 records also match every
official final-level field across both corpora. This is not a
native implementation of those later rules and does not verify
official reordering. [Results](components.json).

Native N1/N2, I1/I2, L1/L2–L4, full P1, RTL rendering/editing,
IME, Wayland and accessibility remain open. No frozen release
or production gate promotion.
