# R30-C-M — complete official Unicode 15.1 line-break test-profile qualification

**Bounded native conformance and Xorg subgate PASS.** Native IDs 165
(4,366 B) and 166 (17,026 B) extend the catalog to 72 real entries,
all 70 earlier entries exact. The previous pinned PZLX151 property
asset/lookup is reused; 47 valid-scalar raw classes admitted, SG is
intrinsically invalid UTF-8. LB28a (AK/AP/AS/VF/VI, dotted-circle context)
implemented in direct x86-64 with existing bounded two-pass records.

All 10,274 official Unicode 15.1 vectors pass both native callable
and actual linked CLI; zero excluded vectors. Official suite uses
Example 7 tailored numeric behavior; untailored default policy is
not established. All 1,112,064 valid scalars match property lookup
and independently produce native maps; all 2,048 encoded surrogates
atomically refused. 8,836 class/context, 13,467 property/context,
1,770 exhaustive Indic contexts, 6,000 mixed random and 2,000 exact
legacy random cases. 16,000 staged transaction differential cases,
six new Indic shape refusals, 31 exact earlier rebuilds and 20 actual
Xorg groups. Live Bengali digits/danda preserved; broader Indic glyph
shaping not claimed.

[ABI and reproducible evidence](../r30cm/README.md) · [Results](../r30cm/components.json)
· [Actual Xorg capture](../r30cm/preview.png).
Full SDK remains 1/14 gates; next R30-C-N: separate versioned
untailored default numeric policy and differential rule qualification,
followed by shaping/bidi interoperability.
