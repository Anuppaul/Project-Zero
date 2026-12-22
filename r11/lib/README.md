# R11 component library

These are link-time components in the [R10 byte format](../../r10/FORMAT.md) with extended symbols. A .z fragment contains instruction bytes, relocation references and constants. An .api fragment declares imported function slots. The SDK embeds selected components into each executable. There is no separate Project Zero shared object to install.

## Contract

Use `../zero --contract` from this directory. A dot and two ASCII letters select a symbol such as `.SY`. The original one-letter references remain valid. State pages use single letters. Symbols share a namespace. Keep exactly one :E. Order imports, objects, events, bodies, then optional XML. The complete [terminal example](../app/report.z) uses four bodies and three component import lists. The library is designed for the [R9 calling convention](../../r9/ABI.md).

| Module | Entry points and responsibilities |
|---|---|
| [base](base.z) | RD reads a file and returns allocated text, NU extracts a keyed unsigned integer, PC computes an integer percentage, LB and TX update GTK text and consume the provided string |
| [system](system.z) | SY updates state and shifts CPU and memory histories. Requires base |
| [io](io.z) | IO with EDI 0 for disk or 1 for network returns a GString and updates rates after SY. Requires base |
| [cpu](cpu.z) | CP returns a GString for logical processors. PU takes PID in EDI and returns per-process CPU. Uses base and system symbols |
| [plot](plot.z) | PG is a GTK draw callback. Tags 0–3 select CPU, memory, aggregate disk and aggregate network. Rates scale to the largest value in their sample history |
| [process](process.z) | PS takes a GtkListStore and a search string. Reads visible /proc entries and updates the table and groups. Use GA before and GD after. The GUI supplies UA for owner names and IC for icon selection |
| [groups](groups.z) | GA creates a name index, GB adds one row, GD writes aggregates to the Apps GtkListStore and releases the index |
| [sensors](sensors.z) | SE accepts a trusted format string with one integer index. Probes indices 0 through 15 and returns allocated text or Unavailable |
| [gpu](gpu.z) | NV resolves NVML dynamically on first use and returns a formatted utilization reading or invokes SE |
| [store](store.z) | DB opens the app database, DS saves the current sample, DL returns a GString of CSV rows. Handle lifetime is the process lifetime |

All entries use System V AMD64. The table and plot helpers are coupled to this data layout. Do not mix unrelated state layouts. Use a single GTK thread. The component library does not provide automatic conflict resolution for writable pages.

| State page | Ownership |
|---|---|
| A | 64-bit fields in order: CPU %, memory %, root %, RAM used and total MiB, swap used and total MiB, root used and total MiB, RX, TX, read and write KiB/s, processor count, uptime seconds, sample number |
| B | Previous counters and monotonic microseconds |
| C–G | CPU identification, parsing scratch and file buffers |
| H, I, J, K | 60 unsigned 32-bit CPU and memory percentages |
| L, M | Optional NVML pointers and transient group index |
| O, P, Q, R | Current CPU ID, PID, process name and state |
| T, U | Database path and handle |
| V through Y | Previous CPU counters, up to 1,024 rows |
| Z | Process parsing scratch |
| a and next 31 pages | 4,096 PID cache slots. The region includes the remaining lowercase pages |

## SDK byte changes

The 16,384-byte zero executable derives from R10. Its native symbol reader at 0x2900 dispatches to byte offsets 0x3600 and 0x3640. Two letters index slots by (first × 128 + second). The state reader at 0x2650 rejects extended state names. The contract starts at 0x3700. In the embedded core, the dynamic string table moves to 0xE00 and SQLite joins the direct dependencies. The core remains 4,096 bytes. Only the SDK uses the extended name parser. See [hex](../zero.hex) and [checksums](../SHA256SUMS).
