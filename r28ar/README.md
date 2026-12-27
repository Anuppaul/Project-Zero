# R28-AR — Independent native outcome verification

Bounded cloud candidate: 3,909-byte literal static Linux x86-64 ELF.
Independently reads exact R28-AQ PZWOUT01 receipt through EOF, verifies
SHA-256 and full phase/status semantics, matches canonical expected
name/token and explicit FD4/FD5 directory identities, and requires
caller-observed raw Linux waitpid status exactly equal to record
status shifted left eight bits. Emits canonical JSON only on consistency.
Exit 0 denotes a consistent successful record; exit 10 denotes a
consistent non-success record, never recovery success.

31 candidate groups: 21 independent verification/admission/fault
groups, four actual private Xorg workflows, six installed native
author groups. All 208 single-byte corruptions, all 208 truncation
lengths, 500 uncertain-phase tuples and rehashed semantic negatives.
Actual producer success, all four sync failures, lease busy, stale
and invalid results, delivery failure, and actual SIGKILL after
a complete receipt but before exit verified using actual waitpid.
Independent test oracle checks exact JSON.

No target data read or synced, no target creation/deletion/replacement,
no compiler/assembler or Python runtime. No authentication or freshness
claim: caller must independently obtain the observed status and
choose trusted authorities. Historical consistency need not match
current target contents. No physical, hosted, accessibility or
production acceptance promotion.

Run `./r28ar/verify.sh`; `--new-only` skips frozen replay,
`--require-external` returns 3 after bounded lab verification.
See [ABI](ABI.md).
