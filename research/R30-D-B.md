# R30-D-B verification and expanded SDK review

Baseline c3389fa. The [inventory](../r30db/inventory.txt) covers all 118 records. The audit checks order, record boundaries, version, alignment, permissions, uniqueness and every payload digest. All 116 prior entries match. There are 105 executable and 13 read-only records in total, including the frozen 20. The new catalog SHA-256 is f2289894a41416db892efc8a71f615f9b9ad92ed54aefc48a9b796f91a5c4e41.

## Evidence

[Reproduce](../r30db/README.md) with the [verification script](../r30db/verify.sh). The preceding R30-D-A suite reproduced its saved results, including 60,000 randomized events and 768,000 pixel comparisons. Both generations rebuilt byte-identically. The expanded native selector linked both new applications and pz-core inspected them.

The chart oracle passed 60,000 events, 1,000 frames covering 5,116,787 pixels, 26 invalid ABI calls, two overlapping buffers, 266 executable frames and seven malformed streams. An initial multi-bar loop stopped at the first sample. The corrected branch passed through 256 samples. A fixed keycode assumption failed on the dummy server. The replacement queries the initial X keyboard mapping. XTest on a private Xorg dummy display exercised click selection, Space, arrows, Home, End, resize, expose, WM close and disconnect. Thirteen window captures matched the CLI reference, which was separately checked against the scalar oracle. Invalid cookie lengths and wrong authentication were rejected.

## Gate review

This review compares the [acceptance matrix](SDK-EXPANSION.md) with catalog contents and the D-A/D-B tests. Historical suites outside these milestones were not rerun. Inventory checks alone cannot demonstrate behavioral coverage.

| Gate | Evidence and outstanding acceptance |
|---|---|
| A | Prior graphics gate passed. ID 119 reused in 212. |
| B | Xorg used here. Native Wayland and XWayland still require tests. |
| C | Prior bounded English/Bengali editing retained. IME, broader shaping and clipboard interoperability remain open. No language expansion here. |
| D | 209–212 cover control state, rounded painting, selection and charts. Reusable label and input bindings, integrated focus, live control dispatch and shared theme work remain. |
| E | No gate acceptance for dropdown, menu, scroll view, list, table, dialog or tabs. |
| F | Need responsive layout, cross-widget focus and assistive technology tests. |
| G | Easing primitives exist. Scheduler, cancellation, invalidation and live pacing tests remain. |
| H | Rounded raster and texture primitives exist. Antialiasing, compositing, shadows, blur, transformed sampling and image assets remain to qualify. |
| I | Specialized text and numeric routines exist. General collections, memory, serialization and utility contracts remain open. |
| J | File operations still require traversal, safe path handling, atomic replacement and recovery tests. |
| K | X11 stream transport covers a narrow use. General TCP, UDP, DNS, HTTP, HTTPS and WebSocket qualification remains. |
| L | Embedded indexing, queries, transactions and integrity recovery remain to qualify. |
| M | Synchronization, queues, worker lifecycle, cancellation and parallel consumers remain to qualify. |
| N | Media I/O, codec scope and integrated expanded release acceptance remain open. |

Only A counts toward the 14 full gates. The chart tests cover a single unsigned series on a software surface. No physical desktop, production or complete SDK certification.
