# R30-C-J — actual native word-aware Bengali Xorg editor

**Bounded authenticated Xorg word-aware editing lab subgate PASS.**
64 genuine catalog entries: 20 frozen, 39 additional RX and five R assets.
All 63 previous descriptors and payloads remain byte-identical.
The frozen SDK release and the R30-C-I expanded selector are unchanged.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 158 | word_action(state, size, action, shift, descriptor, descriptor_size) -> i64 | 14,168 |

Catalog 854,876 bytes, SHA-256
`554f5742309ed6ac9005accb0d4f7444e7d48a49a71f479b704343470cb8700a`.
Native executable 806,616 bytes, SHA-256
`09339594ccbde2ad807946755d551c53094778b7cfd0c5100dbb5b32b46b4f43`.

The new native transactional component 158 extends the 152 contract. State
is the same 2,080-byte scalar-indexed document/clipboard record, and the
eleven grapheme edit actions remain unchanged. Descriptor is nine LE u64:
shape table pointer/bytes, grapheme table pointer/bytes, insertion
pointer/bytes, wrap width (0..960), line-property asset pointer/bytes
(exactly 28,472). Snapshot descriptor and state, apply 136, shape using
147, derive the exact Unicode line-break map using 156 and qualify word
layout using 157. Only then copy the complete working state to the caller.
Any negative return leaves state and clipboard byte-identical. Nonempty
input/table spans must not overlap the state. Stable mapped memory and
pinned immutable assets required, not arbitrary-pointer safety; scratch
not zeroized. 1,024-byte document/clipboard bounds; unsupported line
classes (including Bengali danda in the current profile) refused, not
silently treated as a generic break.

The actual X11 application uses 158 for local and external paste/edit
transactions, and 147/156/157 on every redraw, reusing 135/149/150/151
for grapheme positions, hit testing, reveal and clipped blit. 640x384
source, 528px wrap and 64px row pitch. A whole-grapheme emergency wrap
is used only when no fitting allowed word boundary exists. Trailing
spaces are preserved. Existing navigation, two soft-wrap caret
affinities, vertical selection, mouse drag, wheel scrolling, X11
UTF8_STRING clipboard, resize/restore and bounded transport work on
word-aware geometry. The actual app uses a borrowed authorized connected
FD3 and exact 16-byte MIT-MAGIC-COOKIE-1 stdin contract; no runtime Xlib,
external shaping library, compiler, assembler or Python.

## Evidence

`sh r30cj/verify.sh` replays the prior chain, rebuilds native binaries
with the R30-C-I expanded selector, inspects them with unchanged Core and
runs the external differential tests and authenticated Xorg suite.
16,000 seeded transactions (15,601 committed / 399 atomic refusals),
18 specific transaction cases, 15 descriptor refusals, two line-profile
refusals and 26 exact prior executable rebuilds. The staged differential
oracle uses separately mapped existing components; independent semantic
geometry and exact full-frame RGBX oracle uses external HarfBuzz plus
Python only in the test. 19 actual Xorg groups, including word-vs-cluster
wrap difference, emergency wrap, live space insertion/reflow, clipboard
and both affinities. [Component results](components.json) ·
[Actual GUI results](gui.json) · [Actual Xorg capture](preview.png).

This is an explicit bounded LTR Bengali GUI subgate, not full UAX #14,
general OpenType shaping, bidi, IME, assistive technology, Wayland,
physical owner or production certification. Full expanded SDK gates
remain 1/14.
