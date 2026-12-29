# R30-C-W — Native arbitrary-line L1 and L2 visual maps

Linux x86-64 SysV, Unicode 15.1, one supplied paragraph. Literal
machine bytes; host Python solely packs, links requests and tests.
106 genuine catalog entries (20 frozen + 75 additional RX + 11 R);
all preceding 104 entries are byte-preserved.

| ID | ABI |
|---|---|
| 199 | `reorder(scalars_u32le, count, pinned_asset, descriptor, output, capacity) -> int64` |
| 200 | `text_stage(utf8, bytes, pinned_asset, mode, output, capacity) -> int64` |

Descriptor is three little-endian u64 fields: paragraph level (0/1),
pointer to readable u32 exclusive logical scalar endpoints, endpoint
count. Endpoints must be strictly increasing, nonzero, at most scalar
count and end exactly at count. Empty paragraph requires zero endpoints.
No automatic line breaking in this ABI; caller supplies boundaries.
All arrays and descriptors must be stable/readable for the call; output
must be writable. Trusted pinned asset is the existing 28,384-byte
Unicode property table. Scalar count and capacity bounded to 1,024;
UTF-8 byte length bounded to 1,024, mode 0 LTR/1 RTL/2 auto.
Capacity in 8-byte records; null output/zero capacity validates and
returns logical count. Output may alias scalars, descriptor or endpoints
because publication occurs only after all input consumption.
Negative errno: -22 invalid, -28 insufficient capacity; prior native
UTF-8 errors propagated. No arbitrary address probing.

Each original scalar occupies an 8-byte record, two independent maps:

| Offset | Field |
|---|---|
| 0 | u16 visual-to-logical index (at visual slot; 65535 unused trailing slots) |
| 2 | u16 logical-to-visual index (at original logical slot; 65535 X9 removed) |
| 4 | u16 line ordinal for original logical scalar |
| 6 | u8 L1 final level for original logical scalar; 255 X9 removed |
| 7 | zero |

Visual slots are compact and line-major; removed scalars never split
L2 runs. L1 starts from pre-L1 implicit level byte 25 of native ID 197,
resets the original WS/isolate formatting at each line end and
preceding B/S, skipping X9. L2 reverses maximal active runs at each
threshold descending from highest level through lowest odd. No
cross-line reversal. No odd level means no reversal. ID 200 derives the
paragraph level using the existing strict native paragraph stage and
supplies one line (zero for empty input). B allowed only terminal.

CLI uses mode byte followed by UTF-8; returns records, exit 1 usage,
2 refusal, 3 I/O. Existing native SDK links executable; core inspects it.

```sh
printf '\002A\327\220\327\221' | ./r30cw/fixtures/bidi-reorder | od -An -tu2
sh r30cw/verify.sh
```

Official Unicode 15.1 reorder fields are normalized in source/:
one space-separated reorder field per existing R30-C-R input row,
including empty lines; BidiTest repeats the current @Reorder field
for each data row. Original BidiCharacterTest.txt SHA256
18507f7ec57ec8155b7771dbc88f3e3201ad08eba4dba70e4e095ef628020fa8;
BidiTest.txt SHA256
23413900dddcd2a246440f1f0cf27a3e1e62b3d0aebfa8f44ce241f5950fe956.
Unicode license included. Official cases assume single line; independent
forward L1/group-based L2 oracle verifies arbitrary multiline splits,
including X9-only lines and maximal endpoint arrays. Results in
components.json. No L3, L4, glyph shaping, editing or full P1 claim.

Expanded SDK 1/14 gates; no frozen release/physical/production promotion.
