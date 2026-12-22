# R10 byte references

The [contract](contract.txt) is embedded in zero-sdk. The transport is a small symbolic object notation. Its local resolver performs relocation and expands three fixed instruction forms, so the input is no longer pure hex. No high-level application source, compiler, assembler toolchain or external linker is involved. The author still chooses registers, opcodes, branches and calling conventions.

## Read a real callback

In [Tally](tally.z), `!BI5clicked;` connects the button named by B to label I with tag 5. The clicked signal supplies the tag in ESI. At `:I 013425&S E9%U`, the first instruction adds ESI to the 32-bit counter on page S. The jump reaches U even if the reset handler changes length. U clamps the count, updates the label and title, then releases the formatted string.

| Form | Emission |
|---|---|
| +Pname; / -Wid; | One 48-byte import or object record in declaration order |
| !WB0clicked; | Object index, callback offset, one decimal digit as a u32, padded signal name |
| :A | Bind current payload offset. Uppercase E also writes the entry field |
| @A | Little-endian absolute address of a label or a pointer slot |
| %A | Signed 32-bit label displacement relative to the end of this field |
| &S | Address 0x02003000 + ASCII(S) × 4096, independent of labels |
| >P | FF 14 25 and the absolute import slot address |
| $W | 48 8B 3C 25 and the absolute object slot address |
| /A | E8 and a rel32 displacement to a label |
| "text" | Exact bytes without quotes or implicit terminator. Use 22 for a quote |
| Vertical bar | Switch to GTK and append remaining XML bytes followed by NUL |

Use one case-sensitive ASCII letter per symbol. The 52 names are shared by labels, imports and objects. State has a separate namespace. Refer to state pages consistently. Longer writes may overlap other pages, as Count uses 64 KiB beginning at B. CLI must have :E. GTK uses object zero as its window. No comments. Separate complete bytes with optional space, tab, LF or CR. Padded names use printable non-space ASCII except semicolon. Use 47 bytes maximum for imports and IDs, 35 for signals. Input cap is 1 MiB. The resolver guards its output cursor at 1 MiB between tokens. R9 additionally checks the 256-record limit.

## Native implementation map

| Hex file offsets | Use |
|---|---|
| 0000–0FFF | Adapted R9 ELF header, validation and output paths. Legacy input code is bypassed |
| 1000–1FFF | Unmodified R9 core |
| 2000–22FF | Options, input, pass setup and token dispatch |
| 2300–25FF | Records, signal tags and label binding |
| 2600–28FF | References, quoted bytes and XML |
| 2900–2BFF | Symbol checks, literal bytes and instruction forms |
| 2C00–2FFF | Pass transition, ELF handoff and errors |
| 3000 | Embedded authoring contract |

The SDK uses a separate 18 MiB zero-filled virtual mapping for scratch space. Pass one records offsets and slot addresses. Pass two resolves references and rechecks definitions. The resulting PZ9A payload is passed in memory to the R9 framing checks. Only the ELF lengths change in the embedded runtime. Exit 2 indicates rejection or ordinary I/O failure. Discard output on any failure.

Inspect [the byte mirror](zero-sdk.hex) with a hex viewer. The literal instructions were entered at fixed offsets and tested by disassembly and execution. Wrong branch destinations during development caused rejection of a valid object table and a crash on an unresolved import. Both were corrected and the latter case is in the rejection suite. The parser cannot guarantee valid executable instructions, safe effects, valid XML, compatible call signatures or correct algorithms. Never run unknown native code on a trusted machine.
