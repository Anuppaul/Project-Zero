# R31-J — resident native display and window records

An original record-native desktop on the Project Zero resident OS. No compiler, assembler, Linux display service, X11, Wayland, GTK, Pango or graphics library runs in the guest. Python is external byte placement and verification only. Five exact R30-W SDK records supply shaping and rasterization.

![Actual VM VGA scanout](screen-initial.png)

## Reproduce

Use Linux x86-64, Python 3, QEMU system x86 and OVMF. Run `sh os31j/verify.sh` (existing QEMU/OVMF environment variables respected). `python3 -B os31j/layout.py DIRECTORY` emits the EFI and 64 MiB GPT/FAT32 compressed boot image; `--lab` emits a separate prior filesystem-workload image. The disposable test VM uses i440FX, single CPU, standard VGA (`-device VGA,romfile=`), PS/2 keyboard, COM1, isolated NE2000 socketpair and separate PZFS volume. No public network or valuable disk.

Tab focuses/raises; arrows move; minus/equal shrink/grow; Esc closes; 1/2 opens or focuses either built-in window. Key releases, unrelated keys and saturated geometry do not repaint.

## Native records

- PZDIS001 +0x1a6000: unique eligible VGA, PCI read-only admission, bounded BAR, actual PAT UC check and DISPI readbacks. Dedicated PT +0x372000, exact 300 supervisor RW/NX UC leaves. Backbuffer +0x1b0000; 640×480×32, pitch 2560; each native present copies exactly 1,228,800 bytes. Missing/unsupported/ambiguous devices fail closed.
- PZWND001 +0x1a7000: focus, changes, renders, changed/ignored events, sequence, moves, resizes, closes, reopens, raises, last key/flags. Two 64-byte records +0x1a8000 encode ID, visibility, x/y, width/height, kind, reserved. Back-to-front composition and independent signed rectangle clipping. Workspace x12..628, y64..416; min 224×160. Only trusted keyboard events mutate window records.
- PZTXT001 +0x1aa000: bounded UTF-8 text adapter, exact SDK document ID290, raster ID292, rule data ID177, Unicode ID133 and glyph atlas ID291. Code RX, source/assets RO/NX, private RW/NX canvas, 512 KiB guarded stack. Successful raster is copied to the backbuffer only after validation. The original catalog is unchanged.

The default image uses keyboard-only, two built-in windows and single-line pinned-font English/Bengali text. No physical GPU qualification, pointer driver, arbitrary modes, general IME/BiDi, dynamic app windows or desktop application protocol. OS-11 is native app admission/ABI; OS-12 is release/install/update and broader qualification. See evidence and `research/R31-J.md`.
