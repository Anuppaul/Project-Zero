# R8 binary object and byte provenance

The first 768 bytes of the calculator ELF supplied the dynamic header layout. The resolver loop came from PZ3. The entry target, BSS mapping, file lengths and relocation were adjusted. The task logic and exporter were written as literal x86-64 instruction bytes. Disassembly and tests guided byte corrections. GtkBuilder XML, GTK CSS, symbol names and signal addresses are embedded data. The standalone exporter reuses the first 256 bytes of the R6 CLI header with new lengths. No application compiler, assembler or link editor produced the native instructions. Only the separate C comparator uses GCC.

| Hex offset | Direct ELF role |
|---|---|
| 0000–02ff | Headers and dlsym relocation |
| 0300–06ff | Resolve library calls, load objects and bind callbacks |
| 0800–0cff | Persistence, status and row initialization |
| 1000–17ff | API string table and padding |
| 1800–1dff | Search, insertion, deletion, save, theme, focus and native filter |
| 2000–28ff | Widget names, labels and event table |
| 3000 / 5000 / 5800 | Board, reusable row and CSS |
| 6000 | End of file. Fixed virtual base 0x400000, BSS at 0x410000 |

The 32,768-byte data file has 64 records of 512 bytes. Each has 448 bytes of NUL-terminated UTF-8 title storage, 48 for the due field, priority and completion bytes and 14 reserved bytes. The editor checks size, termination, UTF-8 and enum ranges on loading.

## Static component reuse

The 24,576-byte board.core is a template extracted from the reviewed application, not a separately loaded shared library. Its GTK components, event handlers and storage engine are reused. The component layout is fixed. Per-board fields, signal target addresses and a 64-byte native filter are zeroed. The template alone is incomplete. All bytes become part of the exported ELF. No extra runtime file is read by the exported application.

The board/1 JSON schema is exposed by lab.py contract. Its slots accept bounded text, an accent color, namespace, fixed callbacks and either of two reviewed x86-64 predicate sequences. At offset 0x1d00 the predicate receives the row pointer in r12, API table in rbx and application state in rbp. It returns a visibility flag in eax. The two policies compare priority with 1 or 2. The adapter checks the whole sequence. It never translates arithmetic expressions or calculates branch displacements.

## Binary transfer

The native writer reads exactly one template followed by one object from stdin. The combined input must be shorter than 32,768 bytes.

| Field | Meaning |
|---|---|
| First 24,576 bytes | Static board template or reviewed base ELF |
| PZ8A | Four ASCII magic bytes |
| Repeated to EOF | Little-endian unsigned 16-bit file offset, unsigned 16-bit nonzero length and literal bytes |

Records must be ordered, nonoverlapping and within the template. Exit 2 signals a detected framing or I/O error. The output goes to stdout. The writer handles arbitrary byte ranges. It does not enforce the board schema, authenticate data, execute the output or make it executable. The Python layer checks the template and writer digests, selects only approved slots, and compares every output byte with an independent byte-copy implementation.

A PZ8D change carries magic, 32-byte base and destination SHA-256 values, then a PZ8A record stream. The local adapter checks the base, regenerates the intended destination from the approved manifest, applies the delta and compares bytes. This reduces transferred changes while still writing and verifying the full file. Rebuilding the destination is deliberate in this prototype.

    basenc --base16 -d todo.hex | cmp - todo
    basenc --base16 -d zero-export.hex | cmp - zero-export
