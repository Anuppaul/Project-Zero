# R28-AA — Atomic native report admission receipts

**Bounded lab verification; DBES production remains NOT_ACCEPTED.** Distinct
literal-native publisher and independent inspector, no new release archive
or changes to any frozen native artifact. One binary receipt atomically
publishes exact report bytes together with producer and selected consumer
identity, both raw zero child wait statuses and native SHA-256.

| Native artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [receipt-publisher.elf](../r28aa/fixtures/receipt-publisher.elf) | 22,853 | c9cb027e5490b180c0bf789b2af6a5422baa4b2e96acc41c1d1d371a7ec4a065 |
| [receipt-inspect.elf](../r28aa/fixtures/receipt-inspect.elf) | 2,053 | 33f4ac9030fbbaf730d53cdb9b6b8ed73125c0e9250236a1ec3db2461c8d7145 |

Both exact artifacts authored via the installed signed public lab native
SDK with exact v1 catalog, strict validation, explicit mode-0600 save,
duplicate and wrong digest refused. Literal byte layout tooling external only.
Publisher retains R28-Z's explicit fd4 authority, sealed children, private
report pipe, deadline/cancellation, O_TMPFILE, mode0600, identity checks,
prelink fsync, no-replace atomic link and postlink inode/directory sync.
Resync accepts only canonical validated exact expected receipts, compares full
bytes and identity, syncs without mutation. Inspector takes stdin through EOF
(641-byte bound), verifies canonical fields and SHA-256 via frozen SDK ID 1
and emits exact report bytes only after validation. Both reuse ID 101 write_all.
Local sha digest is unkeyed, not an authenticated attestation.

| Test group | Passing |
| --- | ---: |
| Native independent layout and installed author | 28 |
| Publication/recovery | 37 |
| Arguments and restrictive syscall/crash faults | 32 |
| Actual private TCP Xorg | 6 |
| Native independent receipt inspector | 47 |
| **R28-AA** | **150** |
| Prior R28-Z supported | 2,753 |
| **Cumulative supported** | **2,903** |

Fresh full frozen R28-Z regression replay exited 0 and matched its committed transcript byte-for-byte (SHA-256 c0c26bcc290e8a5c32f87b68cbf65b338ad85d3643c29b7c6d42c941742567ef). New-only verification independently exited 0 and reproduced all nine evidence files byte-for-byte; transcript SHA-256 0d112ae1523ae6250848bd19d878ebbe20993d62395d726613b8a7716f40e116. A redundant second prior replay was started while the first was still running; the count uses only the completed first replay. Inspector
exercised SHA-256 padding boundaries, both actual Xorg receipts, each
metadata field, report digest/content mutation, all single-byte high-bit
mutations of one representative record, malformed framing, closed output
pipe, and intentionally valid caller-constructed record (non-authentication).
Crash tests prove process-level file visibility and recovery, not physical
power loss. No arbitrary app or ledger execution.

[Actual summary receipt](../r28aa/summary-report.receipt) ·
[Actual profile receipt](../r28aa/profile-report.receipt) ·
[Native author](../r28aa/native.txt) · [Publication](../r28aa/publication.txt) ·
[Faults](../r28aa/fault.txt) · [Actual Xorg](../r28aa/xorg.txt) ·
[Inspector](../r28aa/inspect.txt).

[ABI](../r28aa/ABI.md) · [Acceptance ledger feasibility](../r28aa/LEDGER.md) ·
[Reproduce](../r28aa/README.md) · [Source pins](../r28aa/SOURCE-SHA256SUMS) ·
[Artifact pins](../r28aa/SHA256SUMS).

## Unverified boundaries

A caller can forge a well-formed unkeyed record. The inspector verifies
integrity/schema (not JSON semantics) but cannot independently prove real
child execution, producer click history, publisher identity or authenticity.
The authorized directory contract assumes cooperative same-UID behavior;
filesystem calls and inspector stdin/stdout can block, no hard real-time
or physical durability claim. No authenticated acceptance ledger delivered:
an owner-approved trust root and independently authenticated evidence are
needed for gate promotion. R28-U actual filesystem display remains BLOCKED;
real Codex thread, hosted provider, physical desktop/AT-SPI, dependencies,
SBOM/legal, signing and actual power loss remain open. No final C comparison
or original OS phase started.

Next R28-AB consolidates bounded acceptance and owner-run external test
protocol instead of additional packaging.
