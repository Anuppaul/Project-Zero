# R30-C-G — Actual native multiline Bengali Xorg editor

**Bounded authenticated Xorg editing lab subgate PASS.** 59 catalog entries:
20 frozen, 35 additional RX, four R assets. The preceding 57 descriptors
and payloads are identical. 12,654 added RX bytes including embedded prior
native routines. Native x86-64 instruction bytes only; no compiler,
assembler, Python, Xlib or external shaping library in the delivered runtime.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 152 | multiline_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 12,177 |
| 153 | multiline_keysym(keysym,X11_state) -> u64 | 477 |

Catalog 808,981 bytes; SHA-256
`ea169111cfe87e25d71961fbe27e22e2894b6454950fbaa145ab99439c892203`.

152 preserves the 2,080-byte scalar-indexed state and eleven grapheme
actions (136): grapheme left/right, document start/end, select all,
insert, backspace, delete, copy, cut and paste. Descriptor is seven LE
u64 values: shape table pointer/length, grapheme table pointer/length,
insertion pointer/length, wrap width 0..960. Width 0 disables soft wrap.
The descriptor and candidate state are snapshotted, 136 applies the action,
147 shapes LF paragraphs, and 148 qualifies the candidate layout. Commit
only on success, including clipboard changes. Returned negative result
leaves the caller's entire state unchanged. Stable mapped spans and pinned
immutable assets required; no arbitrary-pointer safety guarantee; scratch
not zeroized. Bounded 1,024 UTF-8 document and clipboard bytes.

153 extends 146's packed key ABI with Return and keypad Enter (insert
LF, including Shift+Enter), Up/Down actions 12/13, preserving Shift in
bit 8 for vertical navigation. Control, Alt, Mod3/4/5 excluded for the
four new keysyms. All other keysyms delegated unchanged to 146. Up/Down
are viewport actions in the consuming application, not 152 edit actions.

## Actual consuming application

`fixtures/multiline-editor`: 774,033-byte ELF; SHA-256
`87fa33e65719145777e0009b1ed500d200fbc2b7e39e3c175c783a2a70576b1e`.
Linked by unchanged native SDK, inspected by unchanged Core. Same audited
borrowed connected stream FD 3 and exact 16-byte MIT-MAGIC-COOKIE-1 stdin
contract as R30-C-E. Actual private authorized Xorg test; no owner
physical/production attestation.

640×384 source scene with 592×256 clipped viewport, 528px wrap, 64px row
pitch, 32 px/em pinned Bengali font. Enter, grapheme arrows, document
Home/End, vertical arrows (nearest current x each step; no persistent
preferred column), Shift navigation, mouse click/drag and Shift-click,
wrap boundary affinity retained for mouse and vertical navigation,
keyboard-driven edits canonicalize to last visual stop. Wheel moves one row
independently of caret; expose preserves manual scroll. Caret movement
reveals the active row; actual native X11 UTF8_STRING clipboard copy/cut/paste
supports LF. Selection renders positive-width spans; a selected LF alone
has no separate highlight. Resize scales source scene and transforms
pointer coordinates; >768px in either dimension blanks and refuses new
keyboard/wheel edits; restoration preserves viewport. Right click or WM
close exits; bounded transport and disconnect handling.

## Verification

`sh r30cg/verify.sh` reproduces hashes, prior regression chain, catalog,
native executable, component evidence and actual window capture.
16,000 seeded transactions (15,658 commits / 342 atomic refusals),
18 further specific transactions, 12 descriptor refusals, 1,024 new keymap
cases, 100,608 exact legacy keymap cases, 23 byte-identical prior-executable
rebuilds. 17 actual authenticated Xorg groups with independent HarfBuzz
pixel oracle, exact clipboard and lifecycle checks. [Component results](components.json)
· [GUI results](gui.json) · [Actual Xorg capture](preview.png).

Scope: bounded LTR Bengali pinned profile, greedy grapheme wrap, fixed
viewport geometry/scaled surface, not generic text layout. General OpenType
and script shaping, bidi, UAX #14 word wrapping, IME, Wayland, accessibility
and production acceptance remain open. Expanded SDK full gates 1/14.
