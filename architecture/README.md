# PZ-001 binary architecture

[Byte image](../machine-code/pz001.hex) · [Executable](../binary/pz001) · [UI contract](../ui/README.md)

The Linux x86-64 ELF has six program headers and no section table. The kernel maps a read/execute image at 0x400000 and a separate 1,024-byte zero-initialized writable area at 0x401000. The stack is non-executable. The executable uses fixed addresses. The dynamic loader supplies dlsym. The entry routine resolves GTK, GLib and libc functions into the writable table.

| File offset | Responsibility |
| --- | --- |
| 0x000–0x2ff | ELF, interpreter path, dynamic metadata, symbol and relocation tables |
| 0x300 | Entry and symbol lookup. Two arguments select terminal mode. |
| 0x350 | Initialize GTK, populate the window and bind signals |
| 0x500 / 0x560 | Add and Clear callbacks |
| 0x5a0 | Parse unsigned decimal digits, reject empty or oversized input |
| 0x600 | Validate both operands, add and format the result |
| 0x670 / 0x6b0 / 0x6c0 | Terminal output, normal exit and lookup failure |
| 0x700 / 0x900 | Function names and visible strings |

The first two entry handles are stored at 0x401100 and 0x401108. The label handle is at 0x401110. Formatting uses a 32-byte buffer starting at 0x401118. Each operand is bounded by 999,999,999. The maximum sum fits a signed 32-bit integer.

Inspect each routine independently. Starting disassembly in alignment padding may shift instruction boundaries. The writable region is runtime state and contributes no file bytes.
