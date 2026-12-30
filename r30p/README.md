# R30-P · English and Bengali preedit cursor adapter

This standalone Linux x86-64 System V callable accepts the character index supplied by GTK preedit-changed. Its 100 literal instruction bytes precede an unchanged copy of component 287. Load preedit.bin at offset zero in executable memory. It is position independent. The 168-record catalog and the old ABI remain unchanged.

Use the component 287 [state and action contract](../r30next/textinput.md). For action 0 only, argument five is now a zero-based Unicode scalar index (uint32). The stored caret remains a UTF-8 byte offset. Supply a writable 2,068-byte initialized state and a readable input span of up to 1,024 bytes. The adapter scans continuation bytes, then delegates full UTF-8, state and grapheme validation to 287. Out-of-range positions and positions inside clusters return -22 without publishing changes. Other actions tail-call 287 with the original arguments. Callers must ensure valid mapped memory. This entry is distinct from the byte-index ABI.

SHA-256 of the 18,497-byte callable is b953073896223460ccb92dcb779a1db17dd77b059088003d715db905aac4d85a.

Run from repository root on a private authorized Xorg test host with GTK 3, PyGObject, ICU and the R30-O prerequisites.

    /usr/bin/python3 -B r30p/verify.py r30next/fixtures

External verification rebuilds the bytes from bridge.hex and pinned 287.bin and compares the shipped image. The adapted R30-O GTK oracle exposes the raw character index before its independent byte conversion. The callback passes this index to the native entry and checks the full state against the byte-index reference. Synthetic Gdk keys exercise real GTK signals on private Xorg. The existing ime-edit ELF independently replays byte-index packets.

Debian 13 x86-64 with ICU 76 passed 8,326 cursor comparisons, eight invalid inputs, 94 GTK signals, 101 transitions and two exact CLI replays. The packaged fixture run measured 2,023 ns median per differential call including ctypes and timer overhead. The unchanged R30-O GTK suite also passed. The original consumer does not embed this adapter. System IME integration, broader shaping, visual bidi editing and actual XWayland remain open. No claim of new full gate acceptance.
