# R30-C-F — Native multiline layout, clipping and viewport

Bounded offscreen lab subgate PASS; not full text or production acceptance.
[ABI and reproducibility](../r30cf/README.md). 57-entry candidate; all
previous 52 unchanged. Five new native components (147–151), 7,181 RX
bytes including embedded native shaping. LF paragraphs, whole-grapheme
greedy wrap, row-affinity caret stops, viewport hit/reveal and clipped
pixel blit. Two actual native SDK-linked executables with no compiler or
assembler runtime. 9 independent HarfBuzz documents, 854 document
layouts, 1,400 synthetic wraps, 22,400 hit and 22,400 reveal oracles,
1,800 blits, 128 native CLI queries, 14 CLI refusals, 344,064 exact pixels,
21 exact legacy executable rebuilds.
[Native render](../r30cf/preview.png) · [Results](../r30cf/components.json).
Next: actual native interactive multiline Xorg editor and scrolling.
Expanded SDK full gates remain 1/14; broader font shaping, bidi, IME,
Wayland and production qualification remain open.
