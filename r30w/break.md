# Native Unicode 15.1 default line opportunities in projected composition

IDs 301–303 are additive; existing IDs 167, 295, and 297 retain their exact bytes and original ABI. All native execution is literal x86-64 machine code. Python only packs bytes, checks relocations, and runs external verification.

## ID301 (4,296 bytes)

Same six-register SysV ABI as ID167: `map(text, bytes, asset161, 29656, output, capacity)` returns `bytes+1` or negative errno. The admission limit is extended to 2,048 bytes and output capacity to 2,049. The native effective-record array starts at stack offset 0x1000; raw records move from 0x6000 to 0xa000. The 0x13000-byte private frame is zeroed in full; the effective array includes first/end sentinels even at 2,048 one-byte scalars. The byte-index map is 0 for no break (including inside UTF-8 scalar), 1 for optional, 2 for mandatory/end. Strict UTF-8 decoding, asset contract, overlap and transactional refusal behavior are unchanged.

ID301 is the Unicode 15.1 **default** policy. The official LineBreakTest corpus uses Example 7 tailoring; 34 of the 10,274 expected maps differ intentionally from the default rules. ID301 is verified against an independent default-policy oracle, not claimed to match the tailored map at those 34 boundaries. No new language/dictionary tailoring is inferred.

## ID302 (2,309 bytes)

Layout ABI is the existing ID295 six-register ABI except RCX now requires a mapped pointer to the following exact 40-byte descriptor of five little-endian u64 values:

| Offset | Field |
|---:|---|
| 0 | nonnull projected UTF-8 pointer (even when empty) |
| 8 | exact projected byte count, equal to ID293 header |
| 16 | trusted ID301 line-map callback pointer |
| 24 | trusted pinned ID161 property asset pointer |
| 32 | asset extent, exactly 29,656 bytes |

The projected text is the original committed prefix before the cursor, active preedit, and original committed suffix in one contiguous UTF-8 buffer. Caller supplies a stable matching authentic ID293 projected view, projected source, callback, and property data. The component checks source length, pointer arithmetic, scalar boundaries, identity of each hard-LF source byte, mandatory break semantics and alias against output. It cannot authenticate a mismatched forged glyph projection from its source without repeating the shaper. The private layout frame is 0x20a10 bytes plus 56 bytes saved registers, and the nested map call requires 0x13000 bytes plus its saved registers. The output table is unchanged, including zero-based canonical caret/anchor geometry, group spans, and break-kind field.

Native layout computes the complete default map on the projected text (not independent chunks) and chooses the latest optional opportunity coinciding with the end of a whole shaping group already admitted to the current line. It preserves spaces, contextual advances and LF markers. If no optional boundary fits, ordinary emergency wrapping chooses the boundary immediately before the overflowing shaping group; a too-wide indivisible group is refused. Default opportunities inside shaping groups are intentionally not selected. LF remains the sole admitted hard-break sentinel from ID293; other mandatory break forms require a corresponding shaper/projection representation. Existing shaping-group boundaries, including those created by separate committed/preedit shaping, define emergency wrap safety; this is not a claim of full combined projected EGC segmentation across a preedit edge. Existing editing validation retains ID135. No re-shaping across soft lines, general bidi, ligature GDEF caret lookup or arbitrary unsupported-script shaping is claimed.

## ID303 (1,815 bytes)

The ID297 viewport ABI remains except the renderer descriptor is 128 bytes, with an appended u64 at byte offset 120 pointing to the ID302 descriptor above. The layout callback at byte offset 104 must be ID302; the independently recomputed layout must exactly equal the supplied layout byte table before transactional drawing. Output cannot overlap the new descriptor, projected source, or property asset. Both previous atlas/raster profiles remain supported (IDs 291/292 or 299/300 as the matching pair).

## Executed evidence

Run `/usr/bin/python3 -B r30w/test_break.py`. The oracle imports the existing independent default UAX14 rule semantics and pinned ID161 property data; the official normalized test inputs are independently replayed. The integrated oracle projects actual HarfBuzz glyphs, computes group/default-map wrapping independently and compares exact native output and rendered canvas bytes. The test log contains exact case counts, guard-page transactional rejection tests, and measured native timings. No assertion is made for unsupported shaped text outside the existing ID293/298 English/Bengali repertoire.
