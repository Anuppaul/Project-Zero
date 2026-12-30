# Extended SDK audit · R30-S

[Per-ID test map and hashes](coverage.tsv) · [Component names and ABI references](components.tsv) · [Applications](applications.tsv) · [Selector results](catalog.json) · [Integrated run](../verification.log)

There are 173 versioned records, 158 executable and 15 read-only. A [native selector and Core replay](../catalog_replay.py) selected each one separately, checked aligned placement and permissions, inspected the resulting ELF and refused a changed descriptor digest with empty output. The independent prefix check recovers the R30-N, Q and R catalog hashes. Each of the 170 previous payloads is identical to the [R30-R baseline](https://github.com/Anuppaul/Project-Zero/commit/0e2aa0c2a8038b77113f492ec5bd5a1fb72a4402).

The [kit comparison](../test_kit.py) checked all 85 extracted members, including 43 standalone component copies. All 15 prior programs retain their exact bytes. All 16 static programs relinked byte-for-byte. The GTK window has a separate loader and host ABI test. The 17 programs select or embed 58 distinct IDs directly. The other 115 IDs can still serve historical applications or appear inside other components. The per-ID test map records behavioral evidence independently of application membership.

## Historical behavior

Five external verifiers exercise the pinned R30-R prefix. They map trusted callable bytes for execution and check read-only assets separately. The first 130 records comprise 117 native routines and 13 assets. No runtime changes to historical entries were needed. Each suite has its own oracle, so counts below use that suite's units.

| IDs | Replay and observations |
|---|---|
| 1–5, 100–132 | [161,377 native calls](historical_early.log) across 35 routines and three assets. Includes resolver, hashing, descriptor and memory lifetimes, I/O, graphics, socket transfers, UTF-8 and editor state. |
| 133–144, 169–174, 177–182 | [17 routines and seven assets](fonts.log). 1,240,683 successful calls and 3,402 expected refusals. Unicode grapheme vectors, glyph recipes, masks, kerning, caret geometry and pixels. |
| 145–168, 175–176, 183–185 | [27 routines and two assets](lines.log). 2,475,112 native calls, all 10,274 line vectors per line-map version, profile-specific refusals, 34 differences between numeric policies, editor, keyboard, layout and viewport behavior. |
| 186–208 | [22 routines and one asset](bidi.log). Unicode properties, 91,707 paragraph fields, 861,948 level and reordering vectors, 512 line partitions and 2,566,404 historical glyph pairs. This historical font has no English letters or Bengali block glyphs. Its missing-glyph tests imply no bilingual coverage. |
| 209–224 | [16 widget and UI routines](widgets.log). 17,388 valid calls and 545 expected refusals. Includes control state, chart painting, hit tests, palette, focus, responsive layout and accessibility bits. ID 210 returns the widget count. The previous [ABI description](../../r30da/README.md) misidentified it as pixel count. |

## Application and component regression

The [integrated runner](../verify.sh) checks the identity of the prior executable and raw files before replaying the historical suites. The [full predecessor log](../regression.log) is also retained. The following results apply to the documented lab profiles only.

| IDs | Test path |
|---|---|
| 225–240 | [Motion, rendering, collections and files](../../r30gk/test.py). The tile asset is tested through the exact 49,152-pixel paint output. Includes snapshot recovery and path checks. |
| 241–246 | [Local network peers](../../r30gk/network_test.py) covering DNS, TCP, HTTP, HTTPS and WebSocket success and refusal paths. |
| 247–250, 257–260 | [Database](../../r30next/test_database.py) and [workers](../../r30next/test_workers.py), including transaction, recovery, queue, child and handoff behavior. |
| 267–270 | [Media](../../r30next/test_media.py) covering RGB, BMP, PCM WAV and uncompressed AVI. |
| 277–279 | [Headless Wayland](../../r30next/test_display.py) with a real server, shared buffer descriptors, frame changes and disconnect paths. |
| 287–289 | [Composition](../../r30next/test_textinput.py), [movement](../../r30r/test_move.py), [visual geometry and clipboard](../../r30r/test_visual.py), [local XIM](../../r30r/test_xim.py). |
| 290–292 | [Font and raster comparisons](../test_text.py), [separate oracle and guard pages](../test_independent.py), [live clipboard exchange](../test_clipboard.py). See [R30-S results](../../research/R30-S.md). |

## Open findings

The old shaper refuses valid text such as কিংবা and misses cross-cluster kerning in সংগীত. ID 290 fixes the tested cases. Existing callers keep their original ABI and behavior until they adopt the new IDs. The GTK editor uses host Pango, even during the new clipboard integration test. An external verifier transports the editor's copied bytes to the two standalone clients.

[Desktop probe](desktop.json) records the missing XWayland server, Wayland compositor and external input daemons in this lab. Ordinary Unix stream socket creation failed with EPERM. An inherited socket pair still supported the Wayland protocol test. The [acceptance ledger](../../research/SDK-EXPANSION.md) keeps B and C open. Behavioral replay does not certify unrestricted inputs, a physical desktop or production use.
