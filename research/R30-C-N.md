# R30-C-N — separate default Unicode 15.1 line-breaking policy

Bounded native default-policy and authenticated Xorg subgate.
IDs 167 (4,296 B) and 168 (16,956 B) restore default LB13 and the
fourteen default LB25 pairs per [UAX #14 rev 51](https://www.unicode.org/reports/tr14/tr14-51.html);
previous 72 entries unchanged, 74 genuine catalog entries. Both
policies are link-selectable; no runtime compiler/assembler.

All 10,274 tailored corpus inputs match an independent default oracle
in the callable and standalone native default engine. The old native
profile independently matches all official expected results; 34
default maps differ by one boundary each. 8,109 exhaustive numerical
contexts, five literal discriminators, all 1,112,064 valid scalar
maps, 2,048 encoded surrogate refusals; 16,000 staged transactions,
33 exact prior executable rebuilds and 20 actual Xorg groups.
Full official conformance for an untailored corpus is not claimed:
the official corpus is tailored; broad shaping remains bounded.

[ABI and reproducible evidence](../r30cn/README.md) · [Results](../r30cn/components.json)
· [Actual Xorg screenshot](../r30cn/preview.png).
Full expanded SDK remains 1/14 gates; next R30-C-O expands native
shaping repertoire and mixed punctuation/cluster qualification.
