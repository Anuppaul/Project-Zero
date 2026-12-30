# R30-D widget gate review

The [integrated consumer](../r30dd/README.md) passed the widget scope of [R30-D](SDK-EXPANSION.md) on a Linux x86-64 dummy Xorg display. Baseline bb86ab7. The versioned [catalog inventory](../r30dd/inventory.txt) retained all 122 prior records in order, including payload digests. IDs 217 and 218 bring the total to 124 (111 executable, 13 read-only). The frozen 20-entry release is unchanged.

| Scope | Evidence |
|---|---|
| Button, checkbox, radio, toggle, slider, progress bar and card | D-A state and raster oracles plus D-D XTest events, focus, disabled behavior, release outside, drag clamping, resize cancellation and shared state |
| Label and text input | D-C label differential and multiline tests plus D-D mixed text entry, Bengali grapheme deletion and selection |
| Bars and line graph | D-B event and pixel oracles plus 17 D-D chart captures checked against independent scalar geometry across selection, modes, sample edits and palettes |
| Shared input and painting | D-D 50,000 coordinate cases, 502 palette frames covering 1,555,645 pixels and 20 invalid calls |

The [reproduction script](../r30dd/verify.sh) passed, including D-A through D-C regressions, fresh SDK linking, core inspection, byte comparisons of fixtures, catalog audit and exact screenshot reproduction. D-A compared 768,000 pixels and D-B compared 5,116,787. D-C exercised 20,000 seeded focus cases, 1,000 overlapping palette outputs, 3,680 key routes and 100 label frames. See [checksums](../r30dd/SHA256SUMS) for source, executable, catalog and capture.

The catalog is 2,812,437 bytes with SHA-256 7212f08026ef913a7adaaa1863004608a4d8ffb138e29146403b3be5cbfd2690. The 933,544-byte window has SHA-256 673beca37e916cddaa7bbbc64c2d392a3da521355124518f560ceaa59c80d4e3.

The two passing expanded gates are A and D. This count measures the acceptance matrix only. The demo has one editor, a fixed layout and one unsigned series. General IME, Wayland, accessibility, dynamic layout, physical display validation and production certification remain open. R30-E covers dropdowns, menus, scrolling, lists, tables, dialogs and tabs.
