# Independent acceptance ledger review — R30-W

R30-V counted 12/14 gates: R30-A and R30-D through R30-N passed the
documented bounded lab profiles. R30-B and R30-C remained open. The
owner's deferral of external XWayland and IBus permits a distinct named
bounded profile: Linux x86-64, isolated authenticated Xorg, separately
tested headless native Wayland, pinned LTR English/Bengali font/shaping
and native editing, Unicode 15.1 grapheme/default line opportunities,
local Xlib XIM/XKB, bounded clipboard and native bitmap presentation.

Retain original open XWayland/external IME records; Fcitx5 has no
acceptance evidence. The original R30-C history additionally leaves broader
shaping, full Bidi P1 and RTL directional shaping/editing, arbitrary fonts,
fallback, line-context reshaping and other scripts open. The initial
requested English/Bengali profile is narrower than general Unicode text.
A new 14/14 number must identify the **revised bounded English/Bengali/Xorg
lab profile**, not original unrestricted text/compositor acceptance,
universal SDK completeness or production readiness.

| Gate | Requirement for revised promotion | Evidence / boundary |
|---|---|---|
| R30-B | Actual Xorg presentation, upload, resize, redraw, close, disconnect and lifecycle; prior native Wayland preserved | R30-T 18-check lifecycle and prior native Wayland; R30-W independent test checks startup caret, actual Exposure redraw, unmap/remap, WM_DELETE, external destruction, forced private X client disconnect. Actual XWayland deferred. |
| R30-C | Direct-native editing for pinned English/Bengali, grapheme boundaries, native geometry, selection, wrap, resize, scroll, physical English/Bengali commit, exact clipboard, default UAX14 opportunities integrated into wrapping, transactional refusal | R30-V layout/geometry/raster and HarfBuzz tests; R30-W local Xlib Compose and switched US/Bangla XKB passed on GTK-free host, exact peer clipboard; final layout and pixel oracles/host replay needed. No external preedit or wider scripts inferred. |
| R30-A, D–N | Maintain all prior bounded gates and artifacts, selection/refusal audit | Prior 12 accepted unchanged if exact final release replay and preservation pass. |

The temporary review build used r30w-host/window.py, r30w/expanded.pzc and
r30w/clipboard.py. Its SHA-256 was
b788a017db6bb81bec6853b2e3ae4f932df4e3fee138f253c140ce7964e5bf5d.
Actual independent Xorg tests exited 0:
- test_xim.py: two separately isolated XCOMPOSEFILE tables, physical
  Compose-key sequences, exact English/Bengali clipboard including ক্ষি,
  বাংলা and সকাল; US/Bangla (India) XKB switch and physical Bengali typing,
  English continuation, correct clipboard shortcuts. Native process
  mapped libX11, no GTK/GDK/Pango/Cairo/im-xim module.
- test_lifecycle.py: actual Exposure redraw restores exact full canvas,
  unmap/map restores exact canvas, WM_DELETE and external destruction exit
  cleanly, forced private X client disconnect exits 1 (bounded, not graceful).

Rerun those tests on exact final bytes, record final SHA-256. Release must
reverify deterministic build, unchanged predecessors, every native catalog
selection/corrupt-digest refusal and complete integration/regression suite.

## UAX14 qualification

ID167 default-policy engine, ID161 property asset and historical official
tailored-vector qualification are separate from editor integration.
R30-W extends default policy to projected 2KiB source and connects it to native
layout/viewport; the editor prefers permitted group-end opportunities and
uses emergency shaping-group breaks. The 10,274 independent default-policy
comparisons with 34 differences against Example-7 tailored official vectors,
plus original tailored-vector qualification, support the bounded policy.
They do not establish general paragraph rendering, arbitrary-script
shaping, mandatory breaks outside the admitted font repertoire, or that
every rendered line conforms without emergency wrapping.

Subject to exact final replay, revised 14/14 bounded lab acceptance is
defensible only with the narrower named profile above and original
historical ledger/remaining limitations fully disclosed. Gate count
does not measure engineering effort. No OS work was performed here.

## Frozen R30-W evidence

Final executable SHA-256: 961e010d33092c4206b498926e68edce0744fb8f07a3dc73064ba9f0e6de5e70. Independent final XIM and lifecycle tests exited 0, separately replayed default-policy/layout/viewport test exited 0, and 17 live desktop groups passed after correcting pointer-coordinate clobbering. See the respective logs. The active archive excludes the three historical GTK editor examples, retains all reusable records, and the prior archive remains unchanged.
