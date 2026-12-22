# PZ9A v1 · Linux x86-64

The packer accepts one raw object on stdin or hex with --hex. Hex ignores space, tab, CR and LF and accepts both cases. The entire input including whitespace is capped at 16 MiB. Hex therefore has a smaller effective payload limit. Output goes to stdout. Save it only on success.

## Payload

All scalar fields are unsigned little-endian 32-bit words. Offsets in this document use hexadecimal unless stated otherwise. All offsets inside a PZA are relative to its first byte, mapped at 0x401000.

| Offset | Field | Constraint |
|---|---|---|
| 00 | magic | literal 50 5A 39 41 |
| 04 | mode | 0 terminal, 1 GTK |
| 08 | entry | native code after records, optional zero for GTK |
| 0C | UI | zero for CLI, otherwise first byte of NUL-terminated GtkBuilder XML |
| 10 | I | number of imported symbols |
| 14 | O | number of named objects, zero for CLI, positive for GTK |
| 18 | E | number of event handlers, zero for CLI |
| 1C | length | total decoded bytes including padding |

At 0x20 place I import names, O object IDs, then E event records. Each record is 48 decimal bytes and ends with a zero byte. Use NUL-padded strings. At most 256 records total. An event contains three words (zero-based object index, native callback offset, opaque tag) then a 36-byte signal name field. Use plain registered signal names without detail suffixes. Object 0 must be a GtkWindow or subclass. Other IDs may refer to non-widget objects such as GtkTextBuffer. Unreferenced layout objects need no slot.

Place instructions and read-only data after the tables. In GUI mode, entry and callback targets precede XML, and the last payload byte must be zero. Use GTK 3 object descriptions without embedded signal handlers. The runtime connects events from the records. It keeps the builder for process lifetime, runs optional init, shows the root hierarchy and enters gtk_main. Destroying the root quits the loop.

## Calling convention

| Virtual address | Contents |
|---|---|
| 0x400000 | ELF and core, read/execute |
| 0x401000 | unchanged payload, read/execute |
| 0x02000000 | runtime private data |
| 0x02001000 | ordered array of 8-byte import addresses |
| 0x02002000 | ordered array of 8-byte GObject pointers |
| 0x02003000 | 1 MiB zero-initialized writable application state |

Use System V AMD64. Keep RSP 16-byte aligned immediately before a call. Preserve RBX, RBP and R12–R15. Set AL to the vector register count for variadic calls. Native entry returns a status in EAX.

| Entry | RDI | RSI | RDX | RCX | Result |
|---|---|---|---|---|---|
| CLI | argc | argv | state | imports | exit_group with returned status |
| GTK init | objects | imports | state | payload | zero continues, nonzero exits |

GTK callbacks follow the signal's actual native signature. The zero-extended tag is the final user-data argument. For clicked, RDI is the button and ESI is the tag. Other signals can have intervening arguments and may require a return value. Respect object lifetimes. Use unbuffered output or flush explicitly before returning. exit_group bypasses normal libc cleanup. Imports use dlsym in the process namespace, so symbols must be available there.

## Byte provenance and diagnostics

The ELF header layouts derive from the first 256 bytes of R8 zero-export and the first 768 bytes of the R8 task executable with size and mapping changes. New runtime, packer and application instructions were entered as literal x86-64 bytes. XML and names are embedded data. No assembly source, compiler or linker generates instructions. The hex files are byte mirrors. The core alone is incomplete.

| File | Offset | Responsibility |
|---|---|---|
| zero-pack | 100, 200, 380, 400 | read, validate records, emit, report failure |
| zero-pack | 500, 600, 700, 1000 | options, hex transport, contract text, embedded core |
| zero.core | 300, 400, 480 | runtime imports, application imports, CLI |
| zero.core | 500, 600, 700, 800 | GTK layout, objects, signals, init and event loop |
| hello.pza | 20, 39 | write syscall and greeting |
| count.pza | 80, 100 | streaming read loop and output format |
| ink.pza | 300, 380, 400 | refresh, clear, XML |
| thermo.pza | 320, 390, 3D0, 400 | SSE2 conversion, constants, preset callback, XML |

The packer changes only the two 64-bit RX length fields at core offsets D0 and D8 before appending the payload. Invalid framing or an ordinary I/O failure returns 2. Startup diagnostics return 3 for missing symbols, no display, bad layout, missing/wrong root or object, or unknown signal. App exit codes may overlap. Native crashes and signals have separate OS behavior. Bounds checks do not verify machine instructions, function signatures, memory access, XML semantics or permissions. This fixed-address executable is not a sandbox.
