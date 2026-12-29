# R30-C-W — Native arbitrary-line L1 and L2 visual maps

Two new literal x86-64 reusable components, IDs 199–200. 106
genuine catalog entries (20 frozen + 75 additional RX + 11 R);
previous 104 byte-preserved. The scalar ABI validates arbitrary
exclusive logical line endpoints and produces compact visual-to-logical
and inverse maps, per-original line ordinal and adjusted level.
Removed X9 scalars retain sentinel logical mapping; runs do not cross
lines. Strict UTF-8 single-line wrapper and native SDK-linked CLI
(40,672 bytes). No compiled runtime substitute.

**861,948/861,948 official Unicode 15.1 single-line final level and
visual order cases passed**: 91,707 CharacterTest scalar and UTF-8
paths, 770,241 BidiTest enabled modes. 91,128 independent exhaustive
multiline cases, 2,064 seeded/deep cases, nine hand vectors, 18 invalid
UTF-8 cases, 23 invalid scalar/descriptor/ABI cases, two count queries,
two maximum/alias cases and 97 actual CLI cases. The official dataset
does not claim multiline coverage; independent tests supply it.

[ABI and corpus provenance](../r30cw/README.md) ·
[Machine-readable results](../r30cw/components.json) ·
[Reproduction](../r30cw/verify.sh).

Expanded SDK 1/14 full gates. Next: native L3/L4 combining-mark and
mirroring behavior, then directional glyph shaping and RTL editing.
Full P1, actual Wayland, IME, accessibility, frozen release and
production acceptance remain open.
