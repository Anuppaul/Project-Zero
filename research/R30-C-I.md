# R30-C-I — direct-machine-code catalog capacity qualification

**Outcome:** bounded native laboratory capacity subgate PASS.

The 63-entry reusable catalog at R30-C-H approached the frozen selector's
64-entry limit. A distinct literal-machine-code candidate expands admission
to 1,024 entries and 8 MiB total catalog bytes, without altering wire
protocols, the released executable, native link/inspect stages, the
1 MiB per-entry/selected/ELF limits, or 32-component/256-relocation limits.
The 7,040-byte binary is deterministically reproducible; all catalog
entries remain digest-verified against an externally pinned catalog.

245 native SHA-256 differential and refusal checks; 98 native selector
comparisons with an independent external oracle, including 27 exact
original and 27 exact maximum-catalog executable rebuilds. Actual native
maximum unsigned ID/ABI caller returns 579 as eight stdout bytes.
Test-only padding entries are not SDK features. Existing genuine catalog
remains 63 entries. No production, physical or full-text gate promotion.
Expanded SDK remains 1/14 full gates (7.1% by count).

[Native artifacts, ABI bounds and replay](../r30ci/README.md) ·
[Recorded evidence](../r30ci/components.json) ·
[Expanded SDK acceptance ledger](SDK-EXPANSION.md).

Next: bounded native live word-aware editing and subsequent text gate work.
