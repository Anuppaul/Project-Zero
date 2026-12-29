# R30-C-T — Native W1–W7 weak bidi type resolution

Bounded Unicode 15.1 W1–W7 stage. IDs 193–194 add two literal x86-64
components (explicit-record weak engine and UTF-8 consumer);
100 genuine SDK entries (20 frozen + 69 additional RX + 11 R), prior
98 unchanged. 16-byte records preserve explicit and X10 graph
fields and add weak-resolved type. Native SDK-linked executable
36,576 bytes.

Independent rule-by-rule oracle: 23,324 exhaustive short cases,
2,032 deep/seeded cases, 20 hand-derived vectors; all 91,707
official BidiCharacterTest inputs and 770,241 BidiTest enabled-mode
inputs match the separate W oracle and official X9 masks. Official
intermediate W types are not supplied by the files. A test-only
I1/I2 calculation for strong/number-only paragraphs excluding
L1-sensitive classes matches 4 CharacterTest and 91,767 BidiTest
final-level vectors (91,771 total); no native implicit or final
reorder claim. 352 corrupted explicit bit mutations refused,
18 invalid UTF-8, five ABI refusals, two queries, one full-capacity
alias case and 97 actual native CLI cases.
[ABI](../r30ct/README.md) · [Results](../r30ct/components.json).

Expanded SDK remains 1/14. Next: native paired bracket identification
and N0 bracket direction resolution, then N1/N2 and implicit levels.
Full P1, RTL visual editing, generalized shaping, accessibility,
IME, Wayland and production acceptance remain open.
