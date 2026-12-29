# R30-C-V — Native N1/N2, I1/I2 and single-line L1

Bounded Unicode 15.1 stage. IDs 197–198 add two literal x86-64
components (scalar and strict UTF-8 consumers); 104 genuine SDK
entries (20 frozen + 73 additional RX + 11 R), prior 102 unchanged.
32-byte output retains X/W/N0 data, neutral-resolved type,
pre-L1 implicit level and final single-line L1 level. N1/N2 uses
isolating run graph and sos/eos; I1/I2 parity adjustment and L1
original-class reset implemented natively. Native SDK-linked CLI
40,672 bytes.

11 hand vectors, 23,324 exhaustive short class cases, 2,064
deep/seeded cases and every official Unicode 15.1 single-line
final-level vector match: **91,707 BidiCharacterTest and 770,241
BidiTest enabled-mode cases (861,948 total), native output**.
Unlike R30-C-U this no longer uses test-only later rules to
produce the actual result; external oracle remains an independent
comparison. 18 malformed UTF-8, four scalar refusals, five ABI
refusals, two queries, one full-capacity alias case, 97 actual CLI
cases. Official reorder fields and arbitrary line-boundary
adjustment are not claimed.
[ABI](../r30cv/README.md) · [Results](../r30cv/components.json).

Expanded SDK remains 1/14. Next: native arbitrary line-boundary
L1 and L2 visual reordering, then mirroring/shaping and RTL
editing. Full P1, L3/L4, IME, Wayland, accessibility and
production acceptance remain open.
