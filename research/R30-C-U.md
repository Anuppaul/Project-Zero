# R30-C-U — Native BD16 paired bracket identification and N0

Bounded Unicode 15.1 stage. IDs 195–196 add literal x86-64 scalar
and strict UTF-8 consumer components; 102 genuine SDK entries
(20 frozen + 71 additional RX + 11 R), prior 100 unchanged.
Native 24-byte records retain X/W data, scalar, pair index,
N0 type and flags. The 63-entry stack discards the complete
sequence pair list on overflow; canonical closing equivalents,
mismatch stack unwind, opening order and NSM inheritance tested.
Native SDK-linked CLI 40,672 bytes.

13 hand cases, five overflow boundaries, 640 bracket property
contexts, 3,600 randomized bracket cases; all 91,707 official
CharacterTest inputs and 770,241 BidiTest enabled-mode inputs
match an independent N0 oracle. **External test-only** N1/N2,
I1/I2 and L1 applied to the verified N0 output match all 861,948
official final-level fields, with no claim of native later stages
or reordering. 18 invalid UTF-8 cases, four scalar refusals,
five ABI refusals, two queries, full-capacity alias case and
97 actual CLI cases.
[ABI](../r30cu/README.md) · [Results](../r30cu/components.json).

Expanded SDK remains 1/14. Next: native N1/N2 and I1/I2 (then
L1/L2 reordering). Full P1, RTL visual editing, generalized
shaping, IME, Wayland, accessibility and production remain open.
