# R30-C · English and Bengali composition

[ID 287](textinput.py) implements a UTF-8 editing state for input-method events. The callable and the [stream consumer](fixtures/ime-edit) are literal Linux x86-64 machine code. The component embeds the exact previous scalar decoder 231, extended grapheme segmenter 135 and Unicode 15.1 property data 133. ICU is an independent test oracle.

## System V ABI, version 1

`i64 ime(state*, u32 op, const u8 *bytes, u64 n, u32 a, u32 b)`

Use a zero-initialized 2,068-byte state. Fields at offsets 0, 4, 8, 12 and 16 are little-endian u32 committed length, cursor, selection anchor, preedit length and preedit cursor. Committed UTF-8 occupies up to 1,024 bytes starting at offset 20. Preedit occupies up to 1,024 bytes starting at 1,044. Lengths and positions count bytes. Both selection endpoints and the preedit cursor must lie on extended grapheme boundaries. A reversed selection is valid.

| Operation | Effect |
|---|---|
| 0 | Stage the supplied span as preedit with cursor a. Committed content and selection stay intact. An empty span clears the preedit. |
| 1 | Commit the supplied span over the selection. An empty span removes selected text. |
| 2 | Cancel preedit, preserving the committed state. |
| 3 | Select committed text with cursor a and anchor b. Set both equal for a caret. |
| 4 | Delete the selection or the preceding cluster. |
| 5 | Delete the selection or the following cluster. |
| 6 | Accept the nonempty preedit over the selection. |

Pass a null span and zero length for 2–6. Unused a and b may be zero. Operations 1–6 clear preedit on success. Inserting Bengali virama can unite two previously separate clusters. The resulting cursor snaps forward to the first surviving boundary at or after the insertion end. At a document edge a directional deletion leaves committed text alone.

Success returns committed byte length. Invalid state, embedded NUL, malformed UTF-8, unsupported action, bad cursor or overflow returns -22 with the state unchanged. An incoming span can alias the prior state. Supply mapped, stable buffers and a single writer. Staging protects rejected edits from changing the caller's state and provides no concurrent writer synchronization.

## Consumer and verification

`ime-edit` reads up to 65,536 bytes from stdin. Repeat four little-endian u32 words (op, n, a, b) followed by exactly n payload bytes. Success emits the final state. Rejected streams exit 1 without state output.

Run `python3 -B r30next/test_textinput.py r30next/fixtures` from the repository root. ICU 76 UText provided the independent UTF-8 grapheme offsets for 4,000 seeded transitions and 40 ELF replays. Tests also cover Bengali conjuncts, English combining marks, CRLF, both selection directions, cursor snapping, full buffers, aliasing, malformed records and invalid UTF-8.

This profile consumes explicit input-method events from a host. It does not select a desktop input engine or implement a transliteration dictionary. Coverage concerns editing and composition. Font shaping, glyph coverage and bidirectional layout are separate concerns.
