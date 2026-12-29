# R30-C-E — Actual native Xorg shaped Bengali editor

**Bounded authenticated Xorg Bengali editing lab subgate verified.**
Full R30-C remains open. 52 catalog entries: 20 frozen, 28 additional RX,
four R assets. Prior 50 descriptors and payloads remain byte-identical.
New direct machine code: 11,416 RX bytes (including embedded prior routines).
No assembler, compiler, Python, Xlib or font library in the runtime.

| ID | Version-one SysV ABI | Bytes |
|---|---|---:|
| 145 | shaped_action(state,size,action,shift,descriptor,descriptor_size) -> i64 | 11,066 |
| 146 | bengali_keysym(keysym,X11_state) -> u64 | 350 |

Catalog 788,754 B, SHA-256
`cecb4709d59572b918abd876389b384614945e9344071a5ec3652a743e2003fa`.

## Native reusable components

145 preserves the 2,080-byte scalar-indexed state and 11 grapheme editing
actions of component 136. Descriptor 56 bytes = seven LE u64 fields:
shape table pointer/size, grapheme table pointer/size, insertion pointer/size,
max advance pixels (0..1,024). Stable mapped disjoint spans, trusted immutable
pinned assets, valid state required. The descriptor and state are snapshotted
to private scratch, 136 applies the edit to the candidate, 139 shapes it,
142 determines width. Only successful supported in-width candidates are
committed, including clipboard state. Negative result (including -95
unsupported shaping, -84 invalid UTF-8, -28 capacity/width, -34 invalid
boundary, -22 descriptor) leaves the original state byte-identical.
Width is advance geometry, not arbitrary-font ink bounding. Scratch/tails
are not zeroized; no arbitrary-pointer safety promise.

146 maps X11 Unicode keysyms U+0980..U+09FF (0x01000980..0x010009FF) to
three UTF-8 bytes using literal native instructions, with Control/Alt/
Mod3/Mod4/Mod5 excluded and previously resolved shift/caps levels. Other
keysyms delegated byte-identically to 132. Same packed action ABI as 132.
Not a Bengali IME, transliterator, or dynamic keymap negotiation.

## Actual Xorg application

`fixtures/shaped-editor`, 769,937 bytes:
SHA-256 `c3bc69498623afe291725b11f667bcc18be005d7087d0fcc63f1f7ee2119dda0`.
Unchanged SDK links 20 catalog components (plus authored app), 206
relocations; unchanged Core inspects. Separate RX and R segments,
nonexecutable stack. Same borrowed connected FD3 and exact 16-byte
authorized MIT-MAGIC-COOKIE stdin as earlier editor. No runtime auto-cookie
discovery or authorization bypass.

640 × 320 native field, 32 px/em font-specific Bengali single-line shape
profile, 544 px maximum advance (overwide edits refused, no scroll).
The pinned glyph ink envelope is checked offline for all retained mask-bearing
recipe glyph records, ensuring admitted width fits the frame. Unicode
keymap insertion, whole-grapheme caret and deletion, click-to-nearest
boundary, forward/reverse button-1 drag with live highlight while held,
Shift-click and Shift-arrow select, Home/End and bounded cross-client
UTF8_STRING clipboard. Mouse source coordinates transformed after
nearest-neighbor resize; actual Xorg lab resize to 768 × 384 verified.
Right click or window-manager delete closes. Clipboard type/length/time
checks and bounded deadlines inherited; unsupported profile/overwide
mutations refused without state change. [Actual Xorg screenshot](preview.png).

## Verification

`sh r30ce/verify.sh` checks the entire prior chain, pinned dependencies,
byte/catalog/native ELF rebuild, native transactional ABI, keymap checks and
actual authenticated dummy-driver Xorg with external XTEST keyboard/mouse,
independent HarfBuzz geometry and full-frame pixel reference. 12,000 seeded
transactions (11,476 commits, 524 byte-identical refusals), 24 further
transaction/descriptor checks, 32,768 Bengali keysym checks, 67,840 legacy
keysym exact matches, 23,000 mask-bearing font glyph records checked and
20 exact older executable rebuilds. GUI groups in gui.json; component
counts and ink envelope in components.json.

The actual desktop here is an isolated authenticated Xorg lab, not owner
physical Ubuntu, XWayland or native Wayland. Profile remains bounded:
general OpenType shaping, bidi, arbitrary fonts/scaling, multiline wrapping,
horizontal scrolling, IME, accessibility and broader clipboard protocols
are open. No full SDK, physical or production promotion.
