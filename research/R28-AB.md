# R28-AB — Consolidated acceptance and owner-run external protocol

**Bounded lab milestone. DBES production NOT_ACCEPTED.** No new native
runtime, compiled code or archive. This milestone adds external
verification and owner evidence collection only; the actual publisher and
inspector are exact unchanged directly byte-authored R28-AA binaries.

The [27-gate inventory](../r28ab/gate-audit.json) independently preserves
all 23 R28-X statuses, clarifies current workflow evidence and adds separate
sealed supervision, publication, receipt and authenticated ledger gates.
Counts are dispositions, not a production-completion percentage.

| Gate disposition | Count |
| --- | ---: |
| LAB_VERIFIED | 12 |
| LAB_PARTIAL | 4 |
| BLOCKED | 4 |
| OPEN | 5 |
| DEFERRED | 1 |
| NOT_STARTED | 1 |

The [owner protocol](../r28ab/OWNER-PROTOCOL.md) provides explicit
separate local AF_UNIX Xorg, target Ubuntu 26.04 physical native receipt
workflow, actual Codex thread, hosted provider challenge, dependency
integrity and footprint, security/legal/signing/durability and final
comparison evidence requirements.

[External review intake](../r28ab/PACKET.md) checks fixed role set, original
challenge, baseline and nonce, private directory, bounded regular single-link
files, exact hashes, shape/size, strict JSON and applicable gate-specific
criteria. Malformed packets fail; valid packets are integrity-only,
authenticated=false, gate_promoted=false and --require-acceptance exits 3.
Labeled synthetic hosted receipts are refused as passing candidates;
unlabeled structurally valid forged evidence can still pass integrity but
cannot promote a gate. Nonce is not trusted time, signature or replay
prevention. No authenticated ledger, domain review or production signing
delivered.

Owner collector explicitly requires witnessed physical Ubuntu 26.04
x86-64 4 KiB local X11 and authorized unique cookie; no remote transport,
new grant or xhost bypass. Actual target unavailable here
([blocked preflight](../r28ab/physical-preflight.json)). The native
publisher/inspector bridge was separately exercised against a synthetic
X11 peer: both native modes produce exact receipts, invalid cookie produces
no file, original fd3/4 restored. This is not physical, WM or AT-SPI evidence.

| Test groups | Passing |
| --- | ---: |
| Local acceptance audit/intake | 87 |
| Actual native collector bridge (synthetic peer) | 3 |
| **R28-AB** | **90** |
| Prior R28-AA supported | 2,903 |
| **Cumulative supported** | **2,993** |

Fresh full R28-AA regression replay exited 0, byte-identical to its frozen transcript (SHA-256 0d112ae1523ae6250848bd19d878ebbe20993d62395d726613b8a7716f40e116); all 2,903 prior supported groups retained. New-only replay exited 0, reproducing three evidence files byte-for-byte
([transcript](../r28ab/verify.txt), SHA-256
8357a22343b631dd43e7d1d87a8750b0e05d84ada5f2c4dc016a16db74e9a430).
[Audit cases](../r28ab/audit-tests.txt), [native bridge cases](../r28ab/owner-tests.txt).
External tooling is Python standard library only for audit/intake/collection;
native apps require no new runtime dependency. 
No private data was fetched or transmitted. No external status promoted.

## Next action

R28-AC: first owner-authorized actual external evidence run and independent
review. The 4 blocked gates remain actual-local-display-path, codex-thread,
dependency-record and physical-desktop. Additional open/partial gates remain
as listed. Do not start original OS engineering or mark production accepted
on laboratory results alone. No final C comparison performed.
