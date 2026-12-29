# R30-C-Y — Native Arabic joining, contextual glyphs and mark-base anchors

Five new literal x86-64 RX components (204–208), 114 genuine
entries (20 frozen + 83 additional RX + 11 R), previous 109
byte-preserved. All Unicode 15.1 Joining_Type classes; explicit
logical shaping runs with transparent skipping and ZWJ/ZWNJ;
pinned OFL Noto Naskh Arabic Regular cmap and single GSUB
fina/init/medi substitutions plus nominal advances. Native GPOS
mark-to-base anchor delta query (five classes). Strict UTF-8
single-run consumer. Native SDK-linked executable 26,032 bytes.

**1,112,064/1,112,064 valid scalar joining classes**, 1,110,942
missing cmap probes, 4,488 contextual glyph/advance choices,
**2,566,404/2,566,404 glyph-pair anchor queries** including
67,345 available anchor pairs, 13 hand, 11,310 exhaustive
short run and 1,600 seeded run cases. External HarfBuzz
matches 340 actual contextual glyph/advance sequences and 20
single-base/mark offsets. 35 invalid, two queries, two maximum/
alias, 35 CLI cases. Host fontTools and HarfBuzz test dependencies
are not runtime components. Deterministic build and prior full
regression verified.

[ABI and source provenance](../r30cy/README.md) ·
[Results](../r30cy/components.json) · [Verification](../r30cy/verify.sh).

No full Arabic shaping claim: required ligatures and ccmp,
mark-to-mark/ligature positioning, glyph rasterization, native
bidi-to-shaping run orchestration and RTL editing remain open.
Full P1, IME, Wayland, accessibility and production acceptance
remain open. Expanded SDK 1/14 full gates, no gate promotion.
