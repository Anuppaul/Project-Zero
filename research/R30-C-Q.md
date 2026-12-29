# R30-C-Q — Native Unicode bidi properties and paragraph level

Bounded Unicode 15.1 subgate. IDs 186–188 add one read-only data table
and two literal x86-64 callable components. 94 genuine SDK entries
(20 frozen + 63 additional RX + 11 R); previous 91 unchanged.

All 1,112,064 valid Unicode scalars match the pinned data lookup
(class, mirrored flag, paired bracket type/value, mirror glyph
mapping); all 2,048 surrogate values refused. All 91,707 official
BidiCharacterTest paragraph-level fields match; 30,000 seeded
direction checks, 10 boundary cases, 27 malformed UTF-8 cases,
14 ABI/header refusals and 110 actual linked CLI cases pass. Native
CLI is 32,480 bytes; 1,024-byte single-paragraph scope. No full UAX #9
conformance asserted: P1 general segmentation and X/W/N/I/L levels,
visual reordering, mirror application, RTL shaping and live bidi
editing are still open. [ABI](../r30cq/README.md) ·
[Results](../r30cq/components.json).

Expanded SDK remains 1/14. Next: explicit embedding and isolate
resolution (X rules), including overflow and FSI direction, before
weak/neutral/implicit resolution. Frozen release and production,
physical, Wayland, IME and accessibility status unchanged.
