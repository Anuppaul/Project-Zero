# R31-M — native claim-authorized disk provisioning

Literal x86-64 UEFI code; no compiler, assembler or guest language runtime. Python arranges deterministic PE and media bytes and performs external oracles. This is a bounded extension of R31-L, not a new OS foundation gate.

## Artifacts

- `provision.img.gz`: bootable native operation medium, containing the exact claim/template validator and provision engine.
- `claimed-target.img.gz`: disposable 64 MiB target fixture, initially entirely zero except the exact explicit PZPROV01 claim at LBA100000.
- `python3 -B os31m/build_provision.py DIRECTORY`: regenerate the raw EFI and both deterministic gzip artifacts. The raw provision EFI is embedded in the operation image; the duplicate raw EFI is not independently checked into the repository.
- `sh os31m/verify.sh`: rebuild and compare, CPU + independent model, actual firmware-visible discovery, live provisioning/lifecycle and interruption checks. Inherited full R31-L verification runs first.

**Safety scope:** only the supplied disposable fixture in a VM. The claim is an explicit external authorization marker, not a cryptographic device identity; no automatic blank-drive selection or native creation of the authorization marker is claimed. The native code will not select an all-zero, unmarked drive. Do not attach valuable or physical storage to the harness.

## Native transaction

The firmware-visible unique whole writable disk must have 131072 × 512-byte sectors, exact PZPROV01 full-sector marker containing last-block number 131071 and zero tail, and zero or exact canonical MBR. Discover via UEFI BlockIO; revalidate media ID/pointer and geometry on I/O. Native engine reads all 131072 sectors in 128 × 512 KiB chunks before writing. Each sector must be all-zero or exact expected canonical sector, except the claim marker must match exactly. Unknown or torn bytes are refused without preflight writes. The canonical template is the R31-L byte-exact deployment seed with provisional claim substituted. Shared zero chunks in read-only template reduce operation image size.

Dirty non-header chunks write in ascending order; flush; dirty chunk0 (protective MBR and GPT primary header/table) writes; flush; full 64 MiB exact readback. Only then convert the single claim sector to PZRELID1, flush and exact readback. Identity publication is deliberately the last separate write. Retry on exact canonical-sector subsets while claim remains; already converted identity refuses without writes. This covers sector-aligned partial progress and process loss, not arbitrary torn sectors, physical power-loss guarantees or cryptographic authenticity.

The result is byte-for-byte equal to the prior R31-L deployment fixture: bootable manager ESP plus virgin release partition. The previous installer then writes/selects resident OS; update/rollback and actual resident behavior remain the prior R31-L architecture.

## Scope

Fixed 64 MiB geometry, 512-byte sectors, exact pinned prior seed, firmware-visible devices only. No general-size formatting, Secure Boot, signed future release or physical controller qualification. Original OS-12 physical/security requirement remains open. See [research evidence](../research/R31-M.md).
