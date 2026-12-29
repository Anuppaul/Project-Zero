# R30-C-I — expanded native SDK selector capacity

The frozen R26-G SDK release remains unchanged. This separately named
7,040-byte static Linux x86-64 native selector candidate accepts the same
PZCAT01/PZSDK01 wire format, with enlarged catalog admission.

| Limit | Frozen | Candidate |
|---|---:|---:|
| Catalog entries | 64 | 1,024 |
| Whole catalog bytes (inclusive) | 1,048,576 | 8,388,608 |
| Single catalog entry bytes | 1,048,576 | 1,048,576 |
| Selected total bytes | 1,048,576 | 1,048,576 |
| Selected component descriptors | 32 | 32 |
| Relocations | 256 | 256 |
| Final ELF bytes | 1,048,576 | 1,048,576 |

The catalog digest is supplied independently on argv, not taken as authority
from the catalog. Every entry is validated and hashed, including unselected
entries. IDs are strictly ascending nonzero unsigned 32-bit values. The
selector's bounded linear search now addresses the enlarged ordinal table.
The literal builder reconstructs the original SDK byte-for-byte first;
the embedded native linker and inspector are copied from the pinned release
unchanged. The SHA-256 primitive's sole change is the input bound immediate;
its compression rounds and fixed scratch frame are unchanged. Native
memory regions are disjoint, the request allocation admits all legal
maximum sizes, and the output remains gated on native link and inspection.

The genuine catalog is still 63 entries (20 frozen + 38 additional RX +
5 read-only assets); 1,024 is *capacity*, not implemented components.
Large synthetic test catalogs are generated in memory, never promoted as
reusable SDK content.

## Run the qualification

    sh r30ci/verify.sh

The verifier replays the preceding chain, rebuilds the literal candidate,
compares each fixture, and repeats the independent Python differential
oracle. Python is external packing/testing only, not runtime.
The three oracle modules are derived from R25-B, R25-C and R26-A
independent reference implementations; only the selector bounds change.

Evidence: [components.json](components.json). 245 native SHA-256
differential/refusal checks (including exact 8 MiB, guarded end-of-input,
null and pointer-wrap refusal); 98 native selector/oracle comparisons,
including 1,024 entries, exact 8 MiB, 1,025 entries and size-over-limit
refusal, unselected-entry corruption, invalid pin, descriptor/ABI and
framing refusal, 32 selected entries and 256 relocations at maximum catalog
size. 27 original and 27 enlarged-catalog byte-identical rebuilds form part
of these comparisons. The actual native high-ID fixture selects ID
4294967295/ABI 4294967295, links a literal caller, and produces the
little-endian 64-bit value 579 on stdout using direct syscalls. It runs in a
private temporary working directory with an empty environment; no claim of
namespace isolation or physical target certification.

This is a bounded capacity subgate, not a new full gate, release or
production acceptance. Expanded SDK acceptance remains 1/14. Continue
with native live word-aware editing and remaining text/interoperability
scope, with no need to replace the frozen SDK.
