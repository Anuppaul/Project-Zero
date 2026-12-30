# Expanded SDK — native reusable component acceptance plan

The existing R26-G seven-gate SDK remains 100% **bounded lab acceptance**,
not universal library completeness. This separate expanded SDK workstream
takes priority before the next trust/distribution research milestone.
New delivered framework/runtime instructions must be literal native
machine code, with external byte packing/layout/tests only. Any reused
operating-system dependency or separately supplied library must be
explicitly declared and qualified; no hiding compiled replacement runtime.

## Current R30-W owner-revised acceptance scope (30 December 2026)

**14/14 (100%) for the bounded Linux x86-64, Xorg/local XIM, pinned LTR English/Bengali profile.** This is an explicit narrowing of the original wider interoperability scope, not artificial certification. The project owner deferred XWayland and external IBus. Fcitx and wider shaping/BiDi/font and production qualification are outside this profile. The original 12/14 record below is historical and unchanged.

- Revised R30-B: actual Xorg native host presentation/upload, resize, expose, remap, close, destruction and bounded disconnect PASS; previously qualified native headless Wayland retained. XWayland deferred.
- Revised R30-C: pinned English/Bengali shaping and native default line opportunity/wrap/layout, viewport editing, grapheme navigation, selection, pointer/scroll/resize, local Xlib XIM Compose/XKB physical commits and peer clipboard PASS. Inline external IME preedit, arbitrary-script shaping, BiDi, fallback and line-context reshaping not certified.
- Other 12 previously accepted gates are unchanged. All 181 predecessor records retained; 184 selection and corrupt-digest replays passed. The active kit contains 18 applications and two SDK tools, no Gtk/Gdk/Pango/Cairo ELF dependency. Three legacy GTK applications remain in R30-V only.

See [R30-W](R30-W.md) and [independent gate review](../r30w/GATES.md). No production/OS promotion. Historical ledger follows.

Each gate requires a versioned ABI, reusable native artifacts, deterministic
build, independent positive/negative oracle, an actual consuming application,
legacy compatibility and reproducible evidence. A gate is counted only
after its entire stated scope passes. The gates are not equal effort.

| Gate | Acceptance scope | Status |
|---|---|---|
| R30-A | RGBX software primitives: 4-channel interpolation, monotone Q16 easing, exact scale, rounded rectangle with gradient/texture/opacity, DDA line, native frame and legacy catalog compatibility | PASS |
| R30-B | Native window surface presentation, buffer upload, resize, redraw, disconnect and resource lifecycle in authorized X11/XWayland; planned Wayland qualification separate inside gate | Xorg and [headless native Wayland](../r30next/display.md) PASS. [Owner XWayland runner](../r30t/owner_xwayland.py) requires a real authorized compositor; XWayland OPEN |
| R30-C | Native text/font measurement, Unicode rendering, editable text, selection, clipboard, keyboard navigation | Scalar text, fixed-cell font, basic GUI keyboard, bounded Xorg clipboard and Unicode 15.1 default grapheme lab PASS; bounded Bengali font shaping, variable-width raster and single-line LTR visual cluster/caret/selection and actual bounded Xorg Bengali editing lab PASS; bounded native multiline wrap, viewport scroll/reveal and clipping lab PASS; actual bounded multiline Xorg editing, vertical arrows and wheel scrolling lab PASS; all Unicode 15.1 raw line-break properties and bounded 17-class line opportunities, offscreen word-aware wrapping lab PASS; actual bounded word-aware Bengali Xorg editing, emergency wrap and live reflow lab PASS; all 47 valid-scalar raw classes and all 10,274 official Unicode 15.1 vectors (Example 7 tailoring) with live Bengali digit/danda Xorg lab PASS; separate default numeric policy with differential native/CLI and Xorg lab PASS; 63 additional pinned-font punctuation/number/symbol scalars, mixed Bengali shaping and live keyboard/Xorg lab PASS; bounded Bengali–Latin fallback, canonical aliases, native pair kerning and real Xorg editing lab PASS; [English and Bengali IME composition](../r30next/textinput.md) and [GTK signal replay](R30-L-N.md) PASS. [Native GTK input client, scalar-index stream, English/Bangla XKB and cross-client clipboard](R30-Q.md) PASS on private Xorg. [Strong visual caret, directional selection, vertical movement, pointer, local XIM and GTK/Tk clipboard](R30-R.md) PASS for the tested English and Bengali host profile. [R30-U native composition renderer](R30-U.md) adds ID 294 and a live native composition pane. The [candidate kit](../r30u/) contains **175 records and 19 applications**. Independent verification matched 323,878,912 pixel bytes across 415 rendered views and 61 atomic refusal checks. Fifteen actual Xorg native presentation groups and 15 desktop regression groups passed. All 175 catalog selections and corrupted-digest refusals passed. **12/14 acceptance gates remain verified (85.7%)**. Actual XWayland and external IBus are blocked in the cloud; the upper editing surface retains Pango visual geometry. OS implementation remains deferred.

[R30-T native composition display](R30-T.md) adds ID 293 and the static ime-display client. The [candidate kit](../r30t/) now has **174 records and 18 applications**. Native state-to-glyph projection passed 5,009 positive calls, 5,036 refusal checks and 455 end-to-end streams. All 174 catalog selections and digest refusals passed. A separate 18-check Xorg lifecycle regression passed; the actual XWayland owner runner is blocked in the cloud. **12/14 acceptance gates (85.7%)** remain verified; external desktop IME and native window integration remain open. No OS implementation has begun.

[R30-S native English and Bengali shaping, raster and seven live Xorg clipboard exchanges](R30-S.md) PASS for the pinned profile. [R30-U](R30-U.md) native composition raster and real Xorg delivery PASS for bounded pane; [R30-V native editing](R30-V.md) native geometry, wrapping, selection, scroll, real Xorg and isolated XIM PASS for pinned profile; GTK transitive Pango remains. [External IBus owner test](../r30u/ibus.md) BLOCKED here. Broader native shaping and wider desktop input and compositor interoperability OPEN |
| R30-D | Reusable button, label, input, checkbox, radio, toggle, slider, progressbar, card, chart/graph widgets with state and event contracts | [PASS in bounded Xorg lab](R30-D-D.md) |
| R30-E | Reusable dropdown, menu, scroll view, list, table, modal/dialog, tabs with keyboard and pointer operation | [PASS in bounded Xorg lab](R30-E.md) |
| R30-F | Responsive layout, focus traversal, navigation, accessibility semantics and assistive technology integration | [PASS in bounded Xorg and AT-SPI lab](R30-F.md) |
| R30-G | Time-based native event/animation scheduler, transitions, cancellation, interpolation, bounded repaint and live frame pacing | [PASS in bounded lab](R30-G-K.md) |
| R30-H | Anti-aliased shapes, strokes, alpha compositing, shadows, blur, texture/image sampling, transforms and image assets | [PASS in bounded lab](R30-G-K.md) |
| R30-I | Native general-purpose numerical, string, Unicode, serialization, memory and collection library | [PASS in bounded lab](R30-G-K.md) |
| R30-J | Native filesystem traversal, file management, safe paths, atomic writes and explicit recovery | [PASS in bounded lab](R30-G-K.md) |
| R30-K | Native network API, TCP/UDP, DNS, HTTP, HTTPS and WebSocket with explicit security/dependency boundaries | [PASS in bounded lab](R30-G-K.md) |
| R30-L | Native embedded persistent database: records, queries/indexes, transactions, integrity and recovery | [PASS in bounded lab](R30-L-N.md) |
| R30-M | Native bounded concurrency: synchronization, worker lifecycle, queues, parallel execution and cancellation | [PASS in bounded lab](R30-L-N.md) |
| R30-N | Native multimedia surface/audio/video I/O and documented image/codec scope; test actual consuming apps and integrated expanded SDK release | [PASS in bounded lab](R30-L-N.md) |

Historical prior-profile progress: **12/14 gates verified** (85.7% of identified gates, not effort
or universal completion). **175-entry candidate catalog (160 RX and 15 R data assets; includes the 20 frozen records)**; original released bounded SDK remains 20 entries. Frozen selector limit remains 64 entries. [R30-C-I](R30-C-I.md) separately qualifies 1,024 entries and 8 MiB total catalog bytes, retaining original wire format and selected/ELF limits; no synthetic entries count as genuine components. The genuine 175-entry catalog now requires the expanded candidate; frozen release remains unchanged.
The existing R29-Q lab evidence and production limitations remain unchanged.
Expand the concrete contracts as needed before implementation, record any
scope changes explicitly, and do not label arbitrary unsupported platform,
codec, protocol, visual effect or app capability as complete.

Evidence: [R30-A](R30-A.md) · [R30-B Xorg subgate](R30-B.md). The full R30-B gate is not counted until remaining display compatibility is qualified. [R30-C scalar text](R30-C.md), [R30-C-A keyboard/Xorg clipboard](R30-C-A.md) and [R30-C-B Unicode 15.1 grapheme](R30-C-B.md) and [R30-C-C bounded Bengali shaping](R30-C-C.md) and [R30-C-D visual geometry](R30-C-D.md) and [R30-C-E shaped Xorg editing](R30-C-E.md) and [R30-C-F multiline viewport](R30-C-F.md) and [R30-C-G actual multiline Xorg editing](R30-C-G.md) and [R30-C-H Unicode word-aware wrap](R30-C-H.md) subgates verified independently; full R30-C remains open. R30-C-I is a capacity subgate, not a full acceptance gate. [R30-C-J actual native word-aware Xorg editor](R30-C-J.md) verifies live integration within the existing profile; [R30-C-K expanded line-breaking](R30-C-K.md) qualifies the 34-class profile and native punctuation editing; [R30-C-L contextual line-breaking and property extension](R30-C-L.md) qualifies 42 classes and live Bengali digit/danda; [R30-C-M full official-vector line-break profile](R30-C-M.md) qualifies all 10,274 official Unicode 15.1 vectors in the callable engine and linked CLI, and all valid scalar maps. [R30-C-N default numeric policy](R30-C-N.md) qualifies a distinct default LB13/LB25 mode with 10,274 differential corpus inputs, preserving the official tailored engine; [R30-C-O mixed Bengali repertoire](R30-C-O.md) adds 63 spacing singleton scalars and qualifies mixed punctuation, currency, digits, initial forms and actual native Xorg rendering and editing. [R30-C-P Bengali–Latin fallback](R30-C-P.md) qualifies 276 fallback scalars, 161 canonical aliases, all 76,176 pairs with native kerning and mixed-font Xorg editing. General shaping/bidi and full R30-C remain open.

[R30-C-Q](R30-C-Q.md) qualifies all Unicode 15.1 scalar bidi properties and 91,707 official paragraph fields; full UAX #9 and R30-C remain open. Next: explicit embedding/isolate levels.

[R30-C-R](R30-C-R.md) qualifies explicit bidi embedding/overrides and isolate overflow, plus X9 masks; X10 isolating run sequence construction is next. Full R30-C remains open.

[R30-C-S](R30-C-S.md) qualifies X10 isolating run sequence graphs and sos/eos boundary context. W1–W7 weak-type resolution is next; full R30-C remains open.

[R30-C-T](R30-C-T.md) qualifies W1–W7 weak-type resolution; next native bracket pairing and N0 resolution. Full R30-C remains open.

[R30-C-U](R30-C-U.md) qualifies BD16/N0 paired bracket identification and direction. All official final-level vectors match with external test-only later rules; native N1/N2 and I1/I2 are next. Full R30-C remains open.

[R30-C-V](R30-C-V.md) qualifies native N1/N2, I1/I2 and single-line L1 final levels on all 861,948 official enabled-mode vectors. Arbitrary line-boundary L1 and L2 visual reordering are next. Full R30-C remains open.

[R30-C-W](R30-C-W.md) qualifies native arbitrary-line L1 and L2 visual/logical maps; 861,948 official single-line cases and 91,128 independent multiline cases pass. L3/L4, full P1, directional shaping and RTL editing remain open. Full R30-C remains open.

[R30-C-X](R30-C-X.md) qualifies bounded native base-first combining-mark order and L4 mirror candidate selection with explicit font-mirror-required flag. All valid scalar parity decisions and independent display oracle tests pass. Actual glyph mirroring/mark attachment, contextual RTL shaping/editing and full P1 remain open. Full R30-C remains open.

[R30-C-Y](R30-C-Y.md) qualifies complete Unicode Joining_Type lookup and bounded explicit-run Arabic single-substitution glyph/advance and GPOS mark-base anchors against pinned font data and selected HarfBuzz sequences. Required ligatures, mark stacking, native bidi-to-shaping orchestration and RTL editing remain open. Full R30-C remains open.


[R30-L through N](R30-L-N.md) passed the database, worker pool and multimedia lab gates. The [integrated lab kit](../r30next/) contains 168 records and 13 tested applications. Native Wayland surfaces and English/Bengali composition passed their checks. XWayland and broader text interoperability remain open.

[R30-G through K](R30-G-K.md) passed five bounded profiles covering animation, raster effects, core utilities, private file snapshots and IPv4 client protocols. [Five native applications](../r30gk/) exercise the extended SDK. The catalog reached 152 records.

[R30-F responsive controls](R30-F.md) passed the bounded Xorg and AT-SPI lab. The [Preferences window](../r30f/preview.png) retains focus on [resize](../r30f/compact.png) and exposes checkbox actions and state changes to libatspi. The candidate grew to 130 records.

[R30-E native navigation](R30-E.md) passed the bounded Xorg gate for dropdown, menu, scroll view, list, table, modal and tabs. The [window](../r30e/preview.png) uses three new reusable entries. The E checkpoint held 127 records.

[R30-D-D integrated native controls](R30-D-D.md) passed the R30-D widget gate in the Xorg lab. The [captured application](../r30dd/preview.png) combines bilingual editing, live controls and charts. The D-D checkpoint held 124 records.

[R30-D-C native forms](R30-D-C.md) adds English/Bengali labels, keyboard routing, focus traversal and shared palettes. A native Xorg form exercises mixed text entry and two actions. The D-C checkpoint held 122 records.

[R30-D-B interactive bar and line charts](R30-D-B.md) adds native selection and painting, with keyboard and pointer tests on Xorg. The D-B checkpoint held 118 records.

[R30-D-A native reusable control state and rounded painting](R30-D-A.md): 116 genuine catalog entries (20 frozen + 85 additional RX + 11 R), prior 114 unchanged. Native reusable event/state engine and rounded painter, 6,745-byte SDK-linked offscreen application. 24 hand events, 60,000 randomized events, 250 independent frames / 768,000 pixels, 31 invalid cases, 2 maximum/alias cases, 1 query, 7 native CLI frames and 3 refusals pass. Button, checkbox, radio, toggle, slider, progress and card bounded subgate verified. English/Bengali text evidence retained; further language-specific expansion deferred. Full widget and text gates open; expanded SDK 1/14; no physical/production promotion.

[R30-O independent replay](R30-O.md): 168 positive native selections and Core inspections, 168 wrong digest refusals, all 13 packaged apps across 12 fresh suites and six exact PNGs. [R30-C-LIVE](R30-C-LIVE.md) adds live GTK-to-native callback testing. Both R30-B and R30-C remain OPEN; 12/14 unchanged. No new runtime or release build.

[R30-Q native English and Bengali input](R30-Q.md) adds catalog ID 288, a scalar-index CLI and a [GTK desktop client](../r30q/preview.png). The [lab kit](../r30q/) contains 169 records and 15 applications. All 13 earlier programs rebuilt byte-for-byte. The private Xorg tests passed with US English and Bangla (India) keyboard layouts. Expanded SDK acceptance remains **12/14**. XWayland and broader text interoperability remain open.

[R30-R English and Bengali visual editing](R30-R.md) adds native record 289 and upgrades the [input window](../r30r/preview.png). The [lab kit](../r30r/) contains 170 records and 15 applications. [The audit](../r30r/audit/AUDIT.md) covers all 170 records and identifies 55 selected or embedded directly by packaged applications. Verified on private Xorg with GTK simple input, Xlib local XIM, pointer selection, visual arrows and Tk clipboard exchange. **12/14 bounded gates remain accepted.** Real XWayland, broader native shaping and desktop input services remain open.


[R30-S native English and Bengali shaping](R30-S.md) adds two static clients and three reusable records. The [Linux x86-64 kit](../r30s/) now contains **173 records and 17 applications**. The shaper matched HarfBuzz in 188,136 Bengali cases and 76,176 Latin pairs. The [component audit](../r30s/audit/AUDIT.md) maps each ID to behavioral tests or data checks. **12 of 14 expanded SDK gates passed (85.7%)**. Actual XWayland and broader native text and IME interoperability remain open.
