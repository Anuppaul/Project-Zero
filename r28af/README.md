# R28-AF — native semantic receipt admission

Bounded cloud candidate, independent of frozen v1/v2. The v2 inspector correctly
validates receipt framing, pinned identities and a recomputed report SHA-256;
it deliberately does not validate the JSON report semantics. Thus a
caller-constructed, correctly hashed v2 receipt containing arbitrary bytes can
pass. V3 narrows admission to canonical Inventory Tally reports.

- `receipt-v3.elf` (25,093 B), `inspect-v3.elf` (4,293 B): share exactly
  the same literal native bounded parser and feasibility checks for both modes.
  The publisher calls it before anonymous file staging and during exact-byte
  resync; the inspector calls it before any output. Embedded strict-v8 producer
  and exact summary/profile consumers are unchanged. Existing SDK write and
  SHA-256 components are unchanged.
- `receipt-v3-probe.elf` is test-only. It embeds two tiny literal-native
  consumers that write fixed, correctly framed but semantically impossible
  reports and return zero. Its distinct PZWRCT03 receipt domain is not accepted
  by the candidate inspector. On an empty supervised producer session, both
  children can succeed but the semantic gate returns publisher status 3 and
  neither produces a named file.
- No claim of authenticated provenance or actual row reconstruction: the
  validator shows the report is consistent with *some* valid series of rows.
  A valid feasible report can still be fabricated by a caller; v3 is not a
  signature or independent witness.

## Reproduce

From repo root, use `./r28af/verify.sh`. External tests use Python,
the existing private-Xorg and native authoring lab dependencies, chroot,
user/network namespaces and restrictive seccomp. Runtime is literal native
Linux x86-64 only; no additional library or interpreter. The strict flag
`--require-external` returns 3 because owner-authorized external gates are
still blocked. Default replays the prior R28-AE verification chain.
