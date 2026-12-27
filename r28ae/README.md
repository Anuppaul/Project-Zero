# R28-AE — receipt-strict export failure propagation

Independent bounded Linux x86-64 candidate. Legacy R28-W v7 and R28-AA receipt
v1 remain unchanged and reproducible, including v7's deliberate zero-byte retry
policy. They do not certify that all attempted exports succeeded.

## Reproduced gap

A restrictive seccomp filter denying the 21-byte stdout splice request
produces a zero-byte export failure while the legacy GUI can close normally.
Both frozen summary and profile workflows then publish a valid empty v1 receipt.
This is consistent with v1's ABI (which describes raw process success, not
every click), but unsuitable when admission must fail on any export failure.

## New candidate

- `strict-v8.elf` (12,365 B): zero-byte terminal export failure records a
  permanent sentinel -1 in the existing progress latch; positive partial failure
  retains its actual positive count. Both disable subsequent exports for the
  session. Explicit close, WM close and Escape return status 6 if latched, even
  after edits, reset or resize. A visible warning asks the operator to close and
  restart. No successful prior row is retroactively removed from direct stdout.
- `receipt-v2.elf` (22,853 B): retains exact native sealed child supervision,
  anonymous staging, atomic publication, and fsync/resync protocol. Embeds
  strict-v8 and the exact legacy consumers; uses a new receipt domain and pin.
- `inspect-v2.elf` (2,053 B): validates only v2 domain, version, selected image
  identities, raw zero wait statuses, length and report digest. Rejects v1 and
  the deliberately isolated probe receipt domain.
- `strict-v8-probe.elf` and `receipt-v2-probe.elf` are test-only fixtures.
  The first request is capped at 7 bytes, then a real 14-byte kernel request can
  be denied with a restrictive filter. The probe publisher uses PZWRCT02, never
  the reviewed candidate domain. A natural short return from unmodified
  21-byte transfer requests is still not induced.

No compiler, assembler, new runtime dependency, or change to any existing
catalog/release archive. Native application failure is intentionally stricter
than v7: retry requires starting a new session in this candidate; ordinary
zero-input sessions still admit empty reports if no export failed.
Receipts are integrity metadata, not authenticated attestation or evidence of
physical actions. The producer/consumer race can result in publisher status 5
or 6 for a partial failure; both prevent publication.

## Replay

Run `./r28ae/verify.sh` from repo root. External tests require Python, the
existing signed public lab fixture, MCP dependencies, private Xorg, user/network
namespaces, chroot, output filesystem with O_TMPFILE/linkat/fsync, and seccomp.
The strict flag `--require-external` returns 3; external gates remain blocked.
