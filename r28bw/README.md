# R28-BW — exact candidate SBOM, license declarations and footprint

External byte/metadata audit only, not the DBES runtime. A fresh R28-BR
materialization must match the R28-BT pinned package-tree SHA-256 identity.
The inventory rehashes each RECORD-covered member and verifies the complete
attribution of all 973 files (including each distribution's RECORD).
Raw RECORD parsing retains six excluded external hashed rows that a
metadata API may omit when their paths are absent. Those rows are not installed
or reported as verified candidate files. No payload or license text is uploaded.

The resulting 29-component JSON SBOM includes exact package identity,
source classification, 47 active dependency/specifier edges, aggregate
per-package file hashes and sizes, declared license fields/classifiers,
declared license files and observed license/notice file hashes. There are
23 License-Expression declarations and six legacy-only declarations; 33
observed notice/license/author files, zero unmatched declared license files.
The fields are copied declarations only, not concluded licenses. No copyright,
transitive vendored-code, obligations, compatibility, or legal certification
is inferred.

The candidate's logical package file bytes are 29,218,074; four x86-64 ELF
shared objects total 20,425,808 bytes, included in that total. External readelf
reads their direct DT_NEEDED names without executing them; direct entries
do not prove resolved host dependency closure or static vendored contents.
Sizes exclude interpreter, OS libraries, venv scaffolding, filesystem
allocation, RAM/RSS/PSS and runtime peaks. This is not a DBES native footprint
or a production target benchmark.

sbom.json is the authoritative exact lab inventory. cyclonedx.json is a
CycloneDX 1.5-shaped component/dependency exchange export; internal semantic
comparison is tested, but no official schema-validation or external consumer
conformance claim is made. License declarations are explicitly raw
properties, not license conclusions.

    ./r28bw/replay.sh /private/candidate-wheel-directory /private/certifi.whl

Replay constructs a fresh same-host candidate, compares both exact inventories,
then tests changed license bytes, missing/extra files and symlink refusal,
and restores the original test bytes. No external network request or managed
environment change. Independent legal/security review, target memory/loader
footprint, managed authorization and production acceptance remain open.
