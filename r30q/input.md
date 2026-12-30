# R30-Q input contracts

## Catalog ID 288, version 1

`i64 preedit(state*, u32 op, const u8 *bytes, u64 n, u32 a, u32 b)` follows the System V x86-64 ABI. The entry is 16-byte aligned, RX, 18,497 bytes long and position independent. The first 100 bytes are the R30-P adapter. The remaining bytes are the frozen ID 287. It inherits all [state, buffer and action rules](../r30next/textinput.md) except for argument a of operation 0. That field is the zero-based Unicode scalar index into the pending string. A position inside an extended grapheme, past the last scalar or on malformed input fails with -22 and preserves state. Operation 3 and the returned state retain UTF-8 byte positions. A single caller owns the state and supplies stable, mapped spans.

## Native stream

`ime-scalar` reads zero or more little-endian records on stdin up to a combined 65,536 bytes. Each record is four u32 words (operation, payload byte length, a, b) followed by the payload bytes. Use a=2 after the Bengali cluster কি (two scalars, six UTF-8 bytes) in a preedit packet. The resulting 2,068-byte state reports a six-byte preedit cursor. A following operation 6 with no payload commits the preedit. On any invalid record exit is 1 and no state is emitted. The legacy byte position consumer keeps its original name and ABI. Neither CLI selects a desktop input engine.

## Desktop client

`ime-window` calls the identical ID 288 in native GTK 3 callbacks. GTK supplies UTF-8 and scalar positions. The application owns committed text, caret, selection, preedit and the clipboard request generation counter. It escapes user text before Pango markup. A visible vertical mark indicates the caret. Pending text is underlined. Cursor motion scans to the nearest admitted logical grapheme boundary. Shift retains the selection anchor. The clipboard imports plain text asynchronously and drops stale replies after successful intervening edits or caret changes. GTK and Pango supply desktop presentation, font handling and shaping. The label view scrolls at full capacity. Ctrl shortcuts can use the group-zero Latin symbols while the secondary Bangla group is active.

Surrounding-text requests report committed bytes and their cursor. Delete requests use signed scalar offsets relative to that cursor and a nonnegative scalar count. The native erase helper stages changes, checks both ends against the grapheme map and preserves the pending composition. It rejects out-of-range requests, negative counts and split clusters. Empty admitted deletions preserve selection. Other deletions collapse selection to the translated caret, snapping forward if a splice joins clusters. These rules cover the single-window GTK caller with its own valid state.

The app is an in-memory keyboard input client. It has no file storage or pointer selection. Font coverage depends on the host. Caret navigation is logical. System IME variants, arbitrary visual bidi editing and non-Xorg desktops need their own qualification. It uses the Linux x86-64 loader and host libraries listed in licenses/README.md. The desktop host ELF is distinct from the static Core inspection format.
