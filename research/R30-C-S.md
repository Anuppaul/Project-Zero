# R30-C-S — Native X10 isolating run sequence formation

Bounded Unicode 15.1 X10/BD13 stage. IDs 191–192 add two literal x86-64
components (verified explicit-record graph and UTF-8 consumer);
98 genuine SDK entries (20 frozen + 67 additional RX + 11 R), prior
96 unchanged. Each scalar retains sequence head, next original index,
sos/eos, explicit level and removal/head/tail flags. Native prior
explicit recomputation rejects inconsistent records atomically.
Native SDK-linked CLI 36,576 bytes.

Independent run-group oracle: 23,324 exhaustive short cases,
3,112 deep/seeded cases, seven hand-derived cases, full-capacity
input/output alias test. All 91,707 official CharacterTest inputs and
770,241 BidiTest enabled-mode inputs match the separate graph oracle
and official X9 masks. Official files do not contain X10 intermediate
graphs; official final levels and reorder are not claimed. 352 bit
mutations refused, alternate valid packet accepted, 18 invalid UTF-8,
five ABI refusals, two queries, 97 native CLI cases.
[ABI](../r30cs/README.md) · [Results](../r30cs/components.json).

Expanded SDK remains 1/14. Next: native W1–W7 weak-type resolution
across each isolating run sequence. N/I/L, full P1, RTL editing,
general shaping, IME, Wayland, accessibility and production remain open.
