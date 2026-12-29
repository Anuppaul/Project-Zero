# R30-D-A — Native reusable GUI control state and rounded painting

**BOUNDED LAB PASS; expanded SDK 1/14 full gates, R30-D open.**

Two new literal native reusable components: ID209 state/event engine (1,913 bytes) and ID210 rounded widget painter (3,625 bytes), used by a real SDK-linked 6,745-byte offscreen native executable. Catalog: 116 genuine records (20 frozen + 85 additional RX + 11 R), prior 114 unchanged. Runtime requires no Python, compiler or assembler. See [ABI and reproduction](../r30da/README.md), [test evidence](../r30da/components.json), [native-frame preview](../r30da/preview.png) and [digest manifest](../r30da/SHA256SUMS).

Verification: 24 hand events, 60,000 seeded randomized events, 250 independently rendered frames / 768,000 compared pixels, 31 invalid cases, 2 maximum/alias cases, 1 query, 7 actual native CLI frames and 3 CLI refusals. Prior R30-C-Y regression replayed. Rebuild verifies exact fixture bytes.

Button, checkbox, radio, toggle, slider, progress and card state/painting are bounded to this contract. Labels are passive bounds only; text entry, charts/graphs, live X11 widget binding, flexible themes and full visual/interaction acceptance remain pending. Existing English/Bengali and generic Unicode evidence is preserved; further language-specific expansion is deferred per owner priority. Full text gate remains open. No production, physical, independent-app or OS promotion.
