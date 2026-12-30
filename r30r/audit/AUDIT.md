# Extended SDK component audit

[Current 170-component index](components.tsv) · [Application selections](applications.tsv) · [Detailed predecessor provenance](provenance.tsv) · [Verification log](../verification.log)

The [R30-Q baseline](https://github.com/Anuppaul/Project-Zero/commit/b23b7389039e5c0f32da71829dc7c9741d9d04f7) supplied 169 catalog entries. Each has an ID, version, permission, alignment, size, SHA-256, ABI, milestone, historical evidence and application coverage in the provenance table. [86 document identities](source-pins.tsv) were recorded through the GitHub connector. Repository paths refer to that commit. The [component groups](provenance-groups.tsv) supply the human-readable names. The selector capacity study introduced no extra component.

The sole addition is [ID 289](../input.md), a 465-byte RX visual movement transaction with version 1 and 16-byte alignment. Its SHA-256 is `e4a41b731f1848c8b14bf748366cff73636936ad90718bbe164fbba63de9e0b2`. The upgraded window embeds the exact bytes of 288 and 289. The other 14 applications are byte-identical. All 170 records appear in the archive inventory and the ABI index. 156 are executable and 14 are read-only data.

## What the audit establishes

| Check | R30-Q | R30-R |
|---|---:|---:|
| Native selector links | 169 | 170 |
| Core inspections | 169 | 170 |
| Altered descriptor digests refused with empty output | 169 | 170 |
| Largest linked test ELF | 431,308 B | 431,308 B |
| Directly selected or embedded IDs across 15 applications | 54 | 55 |
| Raw callable or data files matching the catalog | 39 | 40 |

[Q results](catalog-q-final.json) and [R results](catalog-r-observed.json) include each linked length and time. The independent [selector verifier](catalog_replay.py) reconstructs the 168- and 169-record catalog digests. For each ID it links a literal exit body with that record, checks aligned payload identity in the correct segment, runs the native inspector and alters the requested descriptor digest. This tests selection and placement. Executing the unrelated exit body would give no evidence about the selected routine's behavior.

The [inventory verifier](audit_inventory.py) checks the exact Q manifest, raw payloads, [Q application recipes](consumers.tsv) and binary containment. [R kit checks](../test_kit.py) verify preservation and relink the 14 static applications. The desktop ELF has separate host tests. 115 older IDs lack a direct selection in the current recipes. Of those, 57 occur byte-for-byte within other catalog entries. The remaining 58 lack such a complete match. Containment alone cannot prove execution. A new functional test of every historical API has yet to be demonstrated. Use the linked original milestone evidence for those contracts. This audit makes no deletion recommendations based on inclusion counts.

## Gate review

The [acceptance ledger](../../research/SDK-EXPANSION.md) records 12 of 14 bounded gates. The boundaries below separate demonstrated use from additional capabilities outside the tested profiles.

| Gate | Evidence | Boundary |
|---|---|---|
| A | Native interpolation, exact scaling, rounded paint and lines. Current motion and rendering consumers exercise the graphics code. | The historical primitive suite remains separate. |
| B | Private Xorg map, pixels, resize, expose, close and disconnect. Native headless Wayland shared memory, descriptor transfer, frame and teardown. | **Open.** Repeat on real XWayland under an authorized compositor. Two independent servers cannot establish this bridge. |
| C | Native Unicode, pinned font, composition and selection routines. Actual GTK simple and Xlib local XIM, pointer and keyboard movement, wrapping, Tk and GTK exchanges. | **Open.** Host Pango supplies shaping and visual order. Native repertoire, desktop IME services and compositor interoperability still need independent qualification. |
| D | Historical forms, widget states, progress indicators and interactive charts. Current programs use shared paint and input components. | The standalone R30-D-D demo has its own test suite outside the 15 current programs. |
| E | Live tab, list, dropdown, keyboard menu, pointer, paging and modal transitions. | Bounded data model and single-window navigation. |
| F | Responsive preferences, reflow, focus, checkbox roles and libatspi notifications. | No blanket accessibility qualification across editors or assistive clients. |
| G | Timeline traces, interpolation, paced repaint, cancellation and retargeting. | Timing varies with scheduling. |
| H | Coverage masks, blur kernels, image transforms and exact pixels. | Software raster profile. |
| I | UTF-8 scalar decoding, numeric and collection routines, varints, overlap-safe moves and searches. | The profiles cover the documented sizes, character model and data formats. |
| J | Directory traversal, snapshots, atomic publication, interrupted writes, recovery and path checks. | Single-owner directories. Power-loss durability is unverified. |
| K | Local DNS, UDP, TCP, HTTP, host TLS and WebSocket tests. | Controlled peers and documented framing. Public network interoperability is unverified. |
| L | Indexed u32 records, transactions, integrity, contention and restart recovery. | Small, single-key local database. |
| M | Bounded FIFO, worker processes, lifecycle, futex handoff and cooperative cancellation. | Arbitrary worker failures and deadline guarantees are outside this profile. |
| N | RGB, BMP, PCM WAV and uncompressed AVI, independent FFmpeg checks and reproducible packaging. | Physical devices and arbitrary codecs remain outside this test. |

Run `STRICT_PIXELS=1 sh r30r/verify.sh` at repository root. The test reconstructs the Q provenance and compares both its tables. It checks the current package separately and performs fresh native links and refusals for all 170 IDs. The log includes a complete Q regression run. The historical ABI documents are indexed by path and blob identity. The offline runner does not fetch them again.
