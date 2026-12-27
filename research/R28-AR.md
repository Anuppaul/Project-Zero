# R28-AR — Independent native outcome verification

[Candidate](../r28ar/README.md) · [ABI](../r28ar/ABI.md) ·
[Independent verification tests](../r28ar/tests.txt) · [Actual private Xorg](../r28ar/xorg.txt) ·
[Installed native author](../r28ar/author.txt) · [Verification](../r28ar/verify.txt).

New literal native static Linux x86-64 ELF 3,909 bytes; SHA-256
`323f3be7cf2fa52d0e21051e71b90cacc1f053270105319c0f932af94a4fa544`.
Independently parses exact PZWOUT01 record, validates SHA-256 and all
phase/status invariants, matches supplied name/token, checks explicit
FD4/FD5 identity and caller-observed raw waitpid status. Emits bounded
canonical consistency JSON; exit 0 consistent success, 10 consistent
non-success, failure otherwise. No target read/sync or namespace change.

| Evidence | Groups |
|---|---:|
| Independent verification/admission/fault | 21 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 31 |

Independent oracle covers all 208 one-byte corruption positions, all 208
truncation lengths, 500 exhaustive uncertain-phase tuples (nine valid),
rehashed semantic mutations and explicit expectation mismatch. Real
producer normal and refusal outcomes, all actual sync failures, actual
delivery failure, SIGKILL after full receipt but before exit; independent
raw waitpid status checks. Actual fragmented stream delayed trailing
byte refusal and directory identity rename test. Historical consistency
does not establish current contents, authentic record origin or actual
status provenance when supplied by an untrusted caller. No frozen
release changes, 2,993 acceptance baseline unchanged, external gates open.

Next: R28-AS sealed native recovery supervision, directly obtaining actual
producer wait status, exact bounded receipt and independent verifier result
without relying on an externally supplied wait status.
