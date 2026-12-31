# R36 · Native GUI SDK

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [Evidence](../research/R36.md) · [Binary exports](components.json) · [Checksums](SHA256SUMS)

![Notes and Goals on the native VM display](initial.png)

Two independently signed packages use the same Ring 3 client component and a single isolated compositor. Notes captures and restores one in-memory note. Goals marks an editable task done or open and changes its progress target. Both windows support bilingual input. A third signed package exercises permission denial. All guest execution uses hand-authored x86-64 machine bytes. The Python files place those bytes, construct fixtures or run tests outside the guest.

## Keyboard

| Key | Action |
| --- | --- |
| Tab | Switch window through the R35 focus authority |
| F2 | Toggle English and Bengali for this window |
| F3 | Toggle upper or alternate keyboard layer |
| F4 | Select all |
| F5 | Animate from current progress to the slider target |
| F6 | Toggle the second checkbox |
| F7 | Capture or restore in Notes, toggle task completion in Goals |
| F8 | Toggle selection extension while moving |
| Up / Down | Increase or decrease the target by 10 |
| Left / Right | Move by an extended grapheme |
| Home / End | Jump to document start or end |
| Backspace / Delete | Remove the selection, previous or next grapheme |
| Enter | Insert a line break |
| F12 | Restart the compositor. The fault profile raises a real guest exception |
| Esc | Close the focused application |

The [keyboard tables](client.py) use physical set-1 scan positions. On the Bengali base layer, B, A, backslash, L, A types **বাংলা**. K, semicolon, X types **ক্ষ**. Use the language and alternate-layer keys independently. This layout is specific to the SDK. The editor keeps the original UTF-8 bytes in its own address space. A grapheme without a supported shape can appear as a question mark. Correcting the text reprojects it. The bounded renderer signals an unrenderable viewport or layout with a dark red field.

## Application ABI

Use the [R35 window contract](../os35/README.md) with v6 grant 0x08. Open the window with operation 0x32. Issue INT 80h with RAX set to an operation, RCX to the caller slot and RDX to its generation. U is 0x8000001000, the private data page. Slot and generation come from U+16 and U+0. Return codes are signed.

| RAX | Request | Result |
| --- | --- | --- |
| 0x38 | Retain the 128 bytes at U+0x100 under RBX in 0–7 | Zero, or a negative error before replacement |
| 0x39 | Segment the UTF-8 payload of that block, up to 84 bytes | Count of u32 byte-index and scalar-index pairs at U+0x300, including the end sentinel |
| 0x3a | Read the resident PIT count | Unsigned 64-bit tick value |

The client submits one changed record at a time. Coordinates are relative to the window content. The authority checks extents before addition, validates ownership and text endpoints, copies values and damages the old and new footprints. No client-supplied pointers reach the renderer. A stale generation or missing permission returns −13. Invalid control geometry, a split grapheme or invalid control text returns −22. The standalone segmentation request reports malformed UTF-8 as −84.

| Offset | Little-endian control fields |
| --- | --- |
| 0–15 | Four u32 values for x, y, width and height. Maximum 400 × 120, minimum 8 × 8 or 32 × 48 for text |
| 16–27 | Three u32 values for accent RGB, kind and value in 0–100 |
| 28–39 | Three u32 values for payload length, caret and anchor in bytes |
| 40–123 | Up to 84 bytes of UTF-8 for text kinds. The chart reads eight byte percentages. The meter reserves the final four bytes for the animation step |
| 124–127 | Optional four-byte keyboard hint using capitals and digits on kinds 1–4 and 8 |

Kinds 1–8 are a two-state button, checkbox, slider, progress meter, eight-bar chart, label, multiline editor and captioned action. Size a hinted non-text control at least 32 × 24 and a hinted action at least 36 pixels wide. For text, allow 26 pixels for horizontal margins plus the widest cluster and 48 pixels per visible line. The caret follows focus. Vertical scrolling follows the caret and wrapping uses the native Unicode line-break tables.

## Reusing the binaries

[client.bin](client.bin) contains the event loop, control submission, editing and animation. [components.json](components.json) records entry offsets, the only external relocation and hashes. Before signing, patch the four-byte signed little-endian displacement at the activate operand to the callback address minus the address immediately following the operand. The callback handles F7 and returns with RBP, RDI, RCX and RDX preserved. The [two consumers](apps36.py) show the placement and the two callback implementations.

For the bundled loop set RDI to U, RBP to U+0x500, RCX and RDX to the slot and generation. Leave U+0x80 through U+0x4ff available for the timeline, input, staging and boundaries. Place eight control blocks at RBP in editor, language checkbox, option checkbox, layer button, meter, slider, action and heading order. Use values of 0 or 1 for switches and multiples of ten for the target. Call submit with EBX set to each index, then jump to events. It expects an open authorized window and treats a refused submission as a client fault. Custom layouts can use the three requests directly.

[controls.bin](controls.bin) is the service-side paint entry at 0x8000200000. It runs in the pinned compositor with a private stack. R15 selects the immutable scene, R14 the back buffer, R13 the current window and EBX the record index. [records.py](records.py) verifies the R30-W catalog and lays out its code and read-only assets. The code uses IDs 135, 288, 293, 298, 300, 301, 302 and 303 with assets 133, 161, 177 and 299. Client packages carry no font atlas.

The meter takes 128 guest ticks. At step j = min(32, elapsed ticks divided by four and rounded down), its value is the start plus the signed target difference multiplied by j(64−j)/1024, rounded toward zero. Slow presentations may coalesce updates. A second F5 starts from the current value. The immutable snapshot records the step that produced the displayed value.

## Reproduction

Use the [VM lab](../os33e/README.md) with QEMU, OVMF, swtpm and the Q35 signing tools. The Linux x86-64 verification host also needs Python with assertions, cryptography, Pillow, fontTools and libharfbuzz. HarfBuzz is confined to the independent host oracle. Run from the repository root with the lab environment configured.

```sh
(cd os36 && sha256sum -c SHA256SUMS)
python os36/components.py
python os36/repro.py
python os36/differential.py
python -u os36/check36.py 1
python -u os36/check36.py 2 --fault
python -u os36/check36.py 4 --fault
python -u os36/check36.py 8
python -u os36/regress.py legacy
python -u os36/regress.py 4
python -u os36/regress.py secure
```

The GUI test boots a disposable guest twice. The first boot imports signed programs into the catalog. The second reuses the disk and TPM, sends hardware key events through QMP and reads memory and VGA. Add `--artifacts` to the four-CPU run in a scratch copy for new PNGs. Sampling counts and timings may vary. The stored public fixture signatures reproduce the tested clients without retaining any private signing material.
