# R30-C-A — Native editable desktop control and bounded X11 clipboard

**Keyboard and Xorg clipboard lab subgate verified. Full R30-C is still open.**
38-entry candidate (20 frozen, 17 additional RX entries, one R font asset).
All previous 36 entries and their descriptor order remain byte-identical.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 131 | edit_action(state, size, action, shift, insert_ptr, insert_len) -> i64 | 3,189 |
| 132 | keysym_action(keysym, x11_state) -> u64 | 258 |

Both are literal x86-64 code; 131 embeds frozen 125/126/129 bytes
to keep it self-contained. Total added runtime bytes 3,447 (including
those embedded routines). Catalog SHA-256:
`fae98b66db556aad1095102b78c750921c73e51a3f496ad514a9fe64e063be3b`.

## State and keyboard ABI

131 expects a valid mapped 2,080-byte mutable span: little-endian u32 text byte
length, cursor scalar index, anchor scalar index, clipboard byte length;
16 zero reserved bytes; 1,024 text bytes; 1,024 clipboard bytes.
All text and clipboard spans and indices are validated before action.
Return 0 success or negative errno; capacity, UTF-8, range, descriptor and
insert/state overlap validation are fail-closed and preserve state on refusal.
Caller supplies stable mapped memory; no arbitrary-pointer safety contract.
The caller uses zero shift except for moves, and null insert/zero length except
action 6 (valid UTF-8, <=1,024 bytes, disjoint from state).

Actions: 1 left, 2 right, 3 home, 4 end, 5 select all, 6 insert/replace, 7
backspace, 8 delete, 9 copy, 10 cut, 11 paste. Nonshift left/right collapse
selection toward the respective endpoint; shift keeps anchor. Empty copy/cut
and empty local paste are no-ops. Selection uses scalar indices, not graphemes.
Cut snapshots into private stack storage and commits clipboard only after
successful deletion. Buffers contain lengths, not NUL-terminated strings.
Sensitive clipboard/text tails are not zeroized after shortening.

132 maps already-resolved basic ASCII and X11 navigation keysyms to packed
action low 8 bits, shift bit 8, insertion byte count bits 16..23, literal
UTF-8 payload high 32 bits. Zero means ignored. Ctrl+A/C/X/V and shift
navigation supported; Alt/Mod3/Mod4/Mod5 ignored. Keymap resolution occurs
in the consumer, not this routine.

## Native X11 application

`fixtures/native-editor`, 97,608 bytes (including 77,128-byte font asset);
SHA-256 `6102d99dd2d46b83ceea9689299a2e1e1e0a0fa25b52dd933809792e5a743dfe`.
The native SDK links the application against the unchanged Core inspector
and new catalog. RX code, R-only font segment, nonexecutable stack; no
interpreter, Xlib, compiler or font library at runtime.

Borrowed connected X11 FD 3 and exactly 16 authorized MIT cookie bytes on stdin,
no argv. Validated connection and X11 setup/visual, initial server keymap query,
bounded stream transport, 384x256 native field, selection, caret, fixed-cell
horizontal scroll, resize and expose. Left click focuses (no mouse placement),
right click or WM_DELETE_WINDOW closes. Shift and CapsLock handled for
the basic two-level Latin map; live layout changes, IME and complex keyboard
maps are not qualified.

Ctrl+C/X owns actual X11 CLIPBOARD; SelectionRequest supports UTF8_STRING,
TARGETS, property-None fallback and refusal of unsupported targets. Ctrl+V
uses owned selection or one timestamp-correlated external ConvertSelection,
bounded GetProperty of <=1,024 bytes with exact type/format, no trailing
bytes, strict UTF-8 and capacity validation. Keyboard mutations are ignored
while an external transfer is pending; idle timeout resets pending conversion,
response timeout terminates the bounded connection. Actual external paste
supports UTF-8, including supported non-ASCII glyphs; no INCR, MULTIPLE,
clipboard manager persistence, PRIMARY selection or arbitrary X11 protocol
hardening claim. Transport error closes; not claimed secure against other
clients of the same authorized X server.

## Reproducibility and evidence

`sh r30ca/verify.sh` checks source/artifact hashes, entire preceding chain,
exact rebuilds, 20,000 randomized state transitions with canaries, 14
refusals, all 67,584 tested keysym/modifier inputs, 13 previous application
byte-identical rebuilds and 15 actual Xorg test groups (87,626 new checks/groups).
GUI checks include wrong authorization refusal, complete independent pixel
oracles, selection/cut/paste, actual cross-client clipboard ownership and
UTF-8 transfer, malformed/oversized/wrong-type/refused transfer, horizontal
scroll, resize and close/disconnect. [Actual Xorg preview](preview.png).
The preview is a capture from the native window, not a UI mockup.

Still open: Unicode grapheme-aware navigation, shaping/bidi, broader glyph
coverage, variable metrics, IME, full keyboard layout negotiation, broader
clipboard protocols/accessibility, XWayland/native Wayland qualification.
No physical witness or production promotion. Expanded SDK remains 1/14
full gates verified (7.1% by gate count).
