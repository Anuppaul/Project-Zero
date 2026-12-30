# Project Zero · R30-V Linux x86-64 lab kit

Verify the archive SHA-256, extract, and run `sha256sum -c SHA256SUMS` in the extracted directory. All 19 R30-U applications remain unchanged. The new `examples/ime-native-edit` uses native shaping, line wrapping, navigation/hit testing, selection, viewport scrolling and bitmap production. Run it in an authorized desktop. Left/Right, Up/Down, Home/End, Shift selection, Ctrl+A/C/X/V, pointer drag and wheel are supported. Ctrl+Q quits; text is in memory only.

The host still uses GTK 3, GDK, GLib, GObject, Cairo and glibc; GTK transitively loads Pango, but the new editor uses no Pango calls or GTK label geometry. The profile is bounded LTR English/Bengali with pinned fonts, ASCII-space preferred wrapping and emergency shaping-group breaks; it is not a general Unicode text engine. XWayland and external IBus still require real acceptance.

See `abi/layout.md`, `abi/geometry.md`, `abi/viewport.md`, `abi/bullet.md`, the component and application indices, and inventory. Raw .bin files are callable payloads rather than standalone executables.
