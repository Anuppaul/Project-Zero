# R30-C-R — Native explicit bidi embedding, overrides and isolates

Bounded Unicode 15.1 X1–X9 stage. IDs 189–190 add two literal x86-64
components (class-level engine and strict UTF-8 consuming wrapper);
96 genuine SDK entries (20 frozen + 65 additional RX + 11 R), prior
94 unchanged. Maximum explicit level 125; marked X9 removals retain
source index. FSI direction, PDF/PDI unwind, overflow counters and
atomic output verified. Native SDK-linked executable 32,480 bytes.

Exact independent intermediate oracle: 23,324 exhaustive short class
cases, 6,112 deep/seeded cases, seven hand-derived cases, 1 full
capacity alias case; 91,707 official CharacterTest paragraph/X9 mask
cases and 770,241 BidiTest enabled-mode X9 masks (each also compared
to the explicit oracle). Official final levels and reorder are not
claimed; X10/W/N/I/L remain open. 18 invalid UTF-8, seven ABI
refusals, two query cases and 97 actual CLI cases pass.
[ABI](../r30cr/README.md) · [Results](../r30cr/components.json).

Expanded SDK remains 1/14. Next: X10 isolating run sequence formation
with sos/eos context, followed by W1–W7. Full RTL layout/editor,
general shaping, IME, Wayland, accessibility and production acceptance
remain open.
