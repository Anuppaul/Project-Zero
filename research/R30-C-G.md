# R30-C-G — Actual native multiline Bengali Xorg editing

Bounded Xorg lab subgate PASS, not full text, physical or production
acceptance. [ABI and reproducibility](../r30cg/README.md). 59-entry
candidate, prior 57 unchanged; two new direct-native components (152–153),
12,654 RX bytes including prior embedded routines. 774,033-byte native
Xorg editor linked/inspected by unchanged SDK/Core, Enter LF, whole
grapheme movement, vertical arrows, wrap-boundary affinity, actual wheel
and caret scrolling, cross-row drag and UTF8_STRING copy/cut/paste.
16,000 seeded transactions (15,658 committed / 342 atomic refusals),
18 specific transactions, 12 descriptor refusals, 1,024 new keysym checks,
100,608 exact legacy mappings, 23 exact prior executable rebuilds.
17 actual authenticated Xorg test groups, independent HarfBuzz pixel oracle.
[Actual Xorg screenshot](../r30cg/preview.png) ·
[Components](../r30cg/components.json) · [GUI](../r30cg/gui.json).
Fixed bounded LTR Bengali profile; general shaping, bidi, word wrap,
IME, Wayland and broader interoperability remain open. Full expanded SDK
gate count remains 1/14. Next: broaden native text coverage/line-breaking
and bidirectional layout qualification.
