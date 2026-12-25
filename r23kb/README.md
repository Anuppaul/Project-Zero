# R23-K-B — canonical state parser (verified partial milestone)

This is the first isolated component of native status/recovery, not the manager itself. The frozen R23-G decoder contract is the reference for existing committed records. Missing state is a filesystem condition and must be handled by the future manager, not accepted as a persisted generation-zero record.

- `state-check`: 959-byte static Linux x86-64 ELF, reads up to 512 bytes from stdin, requires EOF, echoes exact canonical valid record, exits 0; rejects invalid records with exit 1 and no output. I/O errors can also fail; default SIGPIPE behavior is not a manager acknowledgement contract.
- Internal parser: RSI points to readable input, RDX is length; RAX is generation or -1, RDX and RCX on success point to current and previous 42-byte names (previous zero for null). Names are slices, not NUL-terminated strings. Caller-saved registers and flags may change; no input writes. The harness tests acceptance/echo, not independent register-output assertions.
- Strict canonical ASCII, signed 63-bit positive generation (including maximum), previous distinct from current and only allowed at generation >=2. No leading zeros, trailing bytes, noncanonical whitespace or alternate key order.
- `build.py` packs literal machine bytes, relative displacements and ELF headers only; no compiler or assembler.
- Local Debian 13 x86-64, kernel 6.18.64, Python 3.13.5 external oracle: 38,558 differential cases passed (one-byte substitutions, truncations, boundary generations, seeded multi-byte mutations, oversized inputs). The oracle reproduces frozen G decode semantics for these cases. No dynamic interpreter or shared library required. No timing claim.
- SHA-256 of ELF: 90ea20dfe553932fe87c8ecdd2de11443eca9cd619a7200ed691da87bf17c3c5.

Reproduce from this directory: `python3 build.py`, `sha256sum -c SHA256SUMS`, `python3 test.py`. The binary and hex were published from the tested local bytes.

Pending: integrate parser with private parent open/metadata checks, shared/exclusive lock, pinned stage verification, missing-state output, safe pending cleanup and directory fsync; test actual manager crash/concurrency/consumer compatibility and resources. External R23-G status/recover/rollback remain authoritative. No Ubuntu or physical durability claim. Repository-to-local network access was unavailable, so inherited native fixtures could not be transferred automatically; this component is deliberately isolated. R23-K-A remains the last completed milestone.

## Completed integration

The isolated parser above is unchanged. [R23-K-B report](../research/R23-K-B.md) now records completed laboratory integration:

- `status-recover PARENT status|recover`: 15,061-byte native static ELF, canonical pointer, sealed active profile verification, shared/exclusive lock, safe pending cleanup. No explicit status namespace writes; recovery always requests parent fsync, even if pending is absent.
- `layout.py`: literal-byte layout derived from frozen K-A verification/admission path, with the 604-byte published native parser body/constants copied unchanged from state-check.
- `probe-before-unlink`, `probe-after-unlink`, `probe-after-sync`: test-only SIGSTOP checkpoints.
- `./verify.sh`: checksum, byte reproduction, parser, integration and independent compatibility tests. `python3 bench.py` reproduces paired timings independently. Use a disposable Linux x86-64 filesystem, required native kernel interfaces and Python cryptography for fixture setup.
- External G rollback remains authoritative; no production or physical power-loss acceptance.
