# Project Zero · R30-Q lab kit

Linux x86-64. This separate candidate retains 13 original native programs and adds two consumers of record 288. Check the archive digest against the originating repository before extraction. From this directory run `sha256sum -c SHA256SUMS`.

## English and Bengali input

Run `examples/ime-window` on an authorized desktop with GTK 3.24, GLib, Pango and a Bengali font installed. The app uses the current GTK input method and system keyboard layout. The verification host used a private Xorg server, GTK simple input, US English and Bangla (India). Type or paste text, press Shift with Left, Right, Home or End to select, and use Ctrl+A, C, X and V for select all, copy, cut and paste. Ctrl+Q closes the window. The editor holds up to 1,024 UTF-8 bytes of committed text plus a separate 1,024-byte preedit. A selection must end on grapheme boundaries. The window has no save function. Copy any text you need into another application before closing.

For a headless consumer, run `examples/ime-scalar` with the packet format in `abi/input.md`. Its output can feed `examples/ime-card`, whose stricter per-line limit is 256 bytes. Existing applications using byte positions retain `examples/ime-edit`.

## Inventory and scope

The 169-entry catalog in `catalogs/expanded.pzc` contains 155 executable records and 14 data records. `abi/inventory.txt` records their IDs, alignments and digests. Raw .bin files are callable machine-code data. Never launch them as standalone programs. The native selector and Core inspector apply to the static SDK format. The separate desktop ELF uses dynamic system imports and has its own ELF and runtime checks.

Earlier tool and application usage is documented in `abi/r30n.md`. Its original inventory and count describe the previous archive. For full rebuild and verification instructions see the [repository](https://github.com/Anuppaul/Project-Zero/tree/main/r30q). This lab package is separate from SDK 1.1. XWayland, third-party IME engines, general visual bidi editing, hardware and production certification remain outside the verified scope.
