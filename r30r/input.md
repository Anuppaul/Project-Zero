# Visual editing ABI, version 1

## Record 289

`i64 visual(state*, layout*, editor_fn, move_fn, i32 direction, u32 extend)`

Linux x86-64 System V, position-independent RX, 16-byte alignment, 465 bytes. SHA-256 `e4a41b731f1848c8b14bf748366cff73636936ad90718bbe164fbba63de9e0b2`. The application supplies two trusted function pointers and a borrowed, stable layout of the exact committed UTF-8 bytes. There is no global editing state in this routine. Use one writer and mapped, nonoverlapping storage. Do not re-enter or change the layout or state during a callback.

* The state and `editor_fn` follow ID 288, including its 2,068-byte layout and extended grapheme checks. Resolve pending preedit first. Direction must be −1 for left or +1 for right. Use 0 to collapse at the new caret or 1 to retain the logical anchor.
* `void move_fn(void *layout, int strong, int old_byte, int old_trailing, int direction, int *new_byte, int *new_trailing)` receives strong = 1 and initially old_trailing = 0. This matches [Pango visual cursor movement](https://docs.gtk.org/Pango/method.Layout.move_cursor_visually.html). The callback writes a UTF-8 byte index and a trailing count of Unicode scalars, or an edge sentinel of −1 or INT_MAX in new_byte. The callback owns visual order, line wrapping and font policy.
* The native code validates a private state copy through ID 288, converts the trailing count to a byte offset and retries raw host positions that repeat the original offset or split a cluster. It limits a transaction to 1,025 host calls. The next key starts at the accepted byte offset with zero trailing count. The state does not store an independent weak caret or wrap affinity.
* A return of 1 publishes only the new cursor and anchor. A return of 0 denotes a visual edge. Invalid inputs, pending composition, malformed callback output or exhausted retries return −22. Edges and errors preserve every byte. Function pointers and objects must be genuine and live. Argument validation cannot validate arbitrary addresses.

## Desktop consumer

The desktop ELF embeds both catalog records. The host supplies GTK 3, GDK, Pango, GLib, GObject, glibc, fonts, keyboard maps and input modules. The editing transaction, clipboard lifecycle, event dispatch, geometry handling and draw orchestration are directly authored x86-64. Shaping and the strong/weak caret geometry come from the host. No Python runs inside the client.

The client builds a plain UTF-8 display buffer by inserting preedit at the logical cursor. The preedit underline and selection background use independent byte ranges. [GTK draws the caret](https://docs.gtk.org/gtk3/func.render_insertion_cursor.html) after drawing the text. The IM cursor uses the strong rectangle. Up and Down target the adjacent Pango line and remember the desired x coordinate across short rows. Pointer operations project the nearest hit to an admitted grapheme boundary. A click collapses the selection, Shift-click retains the anchor and a primary drag extends it. Home and End remain document commands. Selections are contiguous in logical byte order, even when visually disjoint.

The client is an in-memory editor with a 1,024-byte committed limit and a separate 1,024-byte preedit limit. It has no save or undo command. It uses CLIPBOARD. No persistent clipboard manager, primary selection service, transliteration dictionary or third-party daemon is supplied.
