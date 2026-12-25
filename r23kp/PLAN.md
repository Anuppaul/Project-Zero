# R23-K-P — versioned native lifecycle distribution
- Pin KO executable, component records and ABI documents to published parent, retain old R23-A archive/signature semantics. Include deterministic existing public lab record, no new production key.
- Reproducible rooted USTAR/GZIP, exact manifest + external release descriptor (including verifier and archive hashes). Include repository license/notice and frozen CC BY text.
- Native read-only installed-kit verifier with independently pinned SHA-256 body, exact directory topology/owner/mode/single-link file size and SHA. Trust external archive pin for verifier itself, avoid self-hash cycle.
- External packaging only; install verified archive into new private root and run all 11 commands with empty PATH from extracted distribution. Compare native verifier against independent C O0/O3, corruption, namespace, failure, reproducibility and previous regression checks.
