# R28-AF receipt v3 ABI

The publisher/inspector interfaces, directory authority, exact raw zero child
statuses, sealed images, effect ordering and receipt offsets/length remain
as in R28-AE. New domain magic is PZWRCP03 and version is 3. Exact digest pins
remain the strict-v8 producer and the legacy summary/profile consumers.
V1, v2 and the test-only domain PZWRCT03 are rejected by the v3 inspector and
resync; old inspectors reject v3. Report lengths are still bounded at 1..512,
and a SHA-256 match is necessary but insufficient.

## Exact semantic grammar

No whitespace except terminal LF, no extra members, reordered members,
duplicate members, strings, sign, exponential or fractional numbers,
leading zeros, NUL or extra trailing bytes. All members appear in the fixed
native consumer order; unsigned integers use 1..6 canonical digits. Both
selectors require 0 <= rows <= 3120, the intersection of the strict six-digit
21-byte row format and both consumer limits.

Summary keys: rows, first, last, min, max. For rows=0 the four snapshot fields
must be null. Otherwise all four must be arrays of exactly three integers
0..999999. Per column, first and last must lie between min and max inclusive.
For rows=1, all four values are equal; for rows>=2, the number of distinct
extrema absent from the endpoints cannot exceed rows-2, since each such
extremum requires an interior observation. This is a feasibility invariant,
not proof of actual captured input.

Profile keys: bytes, rows, fields, empty_fields, quoted_fields, min_columns,
max_columns, ragged_rows. Require bytes=21*rows, fields=3*rows;
empty_fields=quoted_fields=ragged_rows=0; min_columns=max_columns=3 on nonempty,
otherwise both zero. The profile restriction is specific to the frozen
Inventory Tally producer; it is not a general CSV Profile output validator.

On invalid semantic receipt, inspector returns 1 with no output, resync returns
9 without opening/mutating the target, and workflow publisher returns 3 with
no named file before staging. Native bounded cursor compares only in-range
bytes; decimal parser rejects >6 digits before multiplication. Shared parser
scratch uses frame offsets +e40 onward, disjoint from report and digest scratch.

No external acceptance promotion, authenticated provenance, history of actual
GUI actions, physical durability or production certification.
