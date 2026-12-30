# Project Zero · R30-U Linux x86-64 lab kit

Verify the published archive SHA-256 before extraction and run `sha256sum -c SHA256SUMS` in the extracted directory. This kit preserves all 18 R30-T applications and adds ime-native-pane. The [text ABI](abi/text.md) documents the 175-record catalog's new IDs 290 through 292. The two earlier text programs use the native English and Bengali shaper. The separate GTK editor continues to use host Pango.

```sh
printf 'Project Zero   কর্ম সূর্য বাড়ি দৌড় প্রিয় স্বাস্থ্য' | examples/text-ink > sample.bmp
printf 'কিংবা English' | examples/text-shape > glyphs.bin
```

The [visual movement ABI](abi/visual.md) and [input ABI](abi/input.md) cover the GTK window.

## English and Bengali window

Launch `examples/ime-window` in an authorized desktop session. The lab used GTK 3.24, Pango 1.56, GLib, GDK, GObject, glibc, Noto Sans Bengali and private Xorg. The selected GTK input method and installed keyboard layouts determine how you type. The application uses the system dynamic loader. Host libraries, fonts, input tables and services are separately supplied.

Use Left and Right for visual movement, Up and Down for lines, Home and End for document edges, Enter for a line break, and Shift to select. Click, Shift-click or drag with the primary button. Ctrl+A, C, X and V select all, copy, cut and paste. Copy anything you need before Ctrl+Q. Text stays in memory only.

## Native composition view

The [display ABI](abi/display-state.md) documents ID 293 and the ime-display client. Pipe an exact binary ime-scalar state into ime-display to obtain the projected caret, selection and glyph rows. The GTK window still uses Pango; external IME daemons and actual XWayland remain unverified.

## Native rendering in the desktop window

Launch `examples/ime-native-pane` in an authorized graphical session. The added lower pane displays the exact ID 294 native raster produced from live ID 288 state, ID 293 projection and native shaping/atlas assets. The upper editing surface retains Pango visual geometry. Native preview refusal clears it without changing the editor. See [the renderer ABI](abi/render.md).

## Components

`abi/inventory.txt` records permissions, digests and alignment. `abi/components.tsv` indexes every component and its repository documentation. `abi/applications.tsv` maps each application to its direct selections or embedded records. Files ending in .bin are callable payloads, not standalone executables. The static SDK and Core tools cover the static format. The desktop host has separate ELF checks. Prior application contracts are in `abi/r30n.md` and the other ABI files.

This is a bounded lab candidate. Real XWayland, full native shaping, third-party input daemons, physical display acceptance and production qualification remain open. See the [verification guide](https://github.com/Anuppaul/Project-Zero/tree/main/r30u).
