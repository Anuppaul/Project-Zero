# Project Zero · R30-R Linux x86-64 lab kit

Verify the published archive SHA-256 before extraction and run `sha256sum -c SHA256SUMS` in the extracted directory. The 170-record catalog adds the visual movement transaction in `abi/visual.md`. Its dependencies include the editing ABI in `abi/input.md`. The window description there covers the previous logical-only client. This kit upgrades `examples/ime-window` in place. The other 14 applications and the native selector and inspector retain their R30-Q identities.

## English and Bengali window

Launch `examples/ime-window` in an authorized desktop session. The lab used GTK 3.24, Pango 1.56, GLib, GDK, GObject, glibc, Noto Sans Bengali and private Xorg. The selected GTK input method and installed keyboard layouts determine how you type. The application uses the system dynamic loader. Host libraries, fonts, input tables and services are separately supplied.

Use Left and Right for visual movement, Up and Down for lines, Home and End for document edges, Enter for a line break, and Shift to select. Click, Shift-click or drag with the primary button. Ctrl+A, C, X and V select all, copy, cut and paste. Copy anything you need before Ctrl+Q. Text stays in memory only.

## Components

`abi/inventory.txt` records permissions, digests and alignment. `abi/components.tsv` indexes every component and its repository documentation. `abi/applications.tsv` maps each application to its direct selections or embedded records. Files ending in .bin are callable payloads, not standalone executables. The static SDK and Core tools cover the static format. The desktop host has separate ELF checks. Prior application contracts are in `abi/r30n.md` and the other ABI files.

This is a bounded lab candidate. Real XWayland, full native shaping, third-party input daemons, physical display acceptance and production qualification remain open. See the [verification guide](https://github.com/Anuppaul/Project-Zero/tree/main/r30r).
