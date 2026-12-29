# R29-N — Authenticated native execution gate

Successor to [R29-M](../r29m/README.md), preserving offline `verify`
and adding authenticated execution of the exact R29-L release.
The signed manifest and all release bytes remain unchanged.

| Artifact | Bytes | SHA-256 |
|---|---:|---|
| Static `dbes-auth-run` | 14,013 | 849ffbe06e88c6b4317cdae6a25c15904dbe174d2c05a13dd6e1ce5388c316c7 |
| Embedded dynamic checker | 12,464 | 001d024a7ba4866db1dccda05f29af8f07fb7b297302651bf06bd83786add1bc |
| Authenticated R29-L release (separate input) | 540,240 | 9777a5f647da09483ab425248a9f157d9287b1ab61297eef6196df6ba83aed50 |

The static entry admits the exact command/descriptor arity and launches
the pinned checker from fully sealed executable memfd with empty
environment. The checker captures and authenticates the R29-M manifest
and candidate regular file into bounded private memory, using Ed25519,
the exact frozen profile, whole and ordered segment digests. It never
reopens either source by pathname.

In run mode, it writes only the authenticated capture to a new
executable memfd, moves it to distinct CLOEXEC FD10 (requires an FD
limit permitting FD10), applies and checks the full seal mask, reads the
sealed candidate again and compares its full SHA-256 to the signed
expected digest. Only then does it map the authority FDs and invoke
execveat on that same descriptor. Candidate and manifest source FDs are
closed/replaced, no untrusted path or environment reaches the release.
The kernel, system loader and libsodium.so.23 remain trusted. No
compiler, assembler or Python runtime in this execution path.

## Native ABI

Common FD0–2 are standard I/O, FD3 is the opened candidate, FD4 the
opened signed manifest. R29-M `verify` accepts these alone and returns
the exact serialized verified manifest.

| Entry command | Additional authority |
|---|---|
| `dbes-auth-run verify` | None |
| `dbes-auth-run run rc1|rc2 COMMAND` | FD5 managed parent |
| `dbes-auth-run run bootstrap install|verify` | FD5 control parent |
| `dbes-auth-run run bootstrap resync|recover-stage|quarantine-stage owner-verified-quiescent` | FD5 control parent |
| `dbes-auth-run run bootstrap launch SELECTOR` | FD5 control, FD6 managed, FD7 anchor |

RC1/RC2 COMMAND is exactly one of admit, stage, publish, inspect,
inventory, retain, restore, sync-published, sync-retained.
The release's existing private-directory ownership, leases and signed
request rules still apply. All authority descriptors must be ordinary
open descriptors, not O_PATH. Missing FDs, invalid selector/arity and
bad authentication refuse before execution. The native downstream
ABI receives the same stdin/stdout, with only its mapped authority
descriptors and empty environment. On successful dispatch its output
and exit status apply. Gate returns 1 for admission/authentication or
sealed-byte verification refusal, 4 for preparation/exec I/O failure.
No extra success report is mixed with downstream stdout. A downstream
failure can still represent an uncertain filesystem commit; follow
the R29-L inventory/recovery rules.

## TOCTOU qualification and test limits

- The released gate is exercised with an already-open candidate whose
  pathname is subsequently replaced, and independently refuses a
  newly opened invalid replacement. The executable image is derived
  from captured and authenticated bytes, not the source path.
- The cloud sandbox rejected ptrace (EPERM). Two separate test-only
  native builds are therefore constructed by the external verifier:
  one pauses immediately after authentication while the test overwrites
  both original file contents, then resumes the common sealed execution
  path; the other corrupts a byte in the new memfd before sealing,
  and the sealed rehash refuses. Both probes are transient and neither
  is embedded in or published as a runtime executable. These are not
  production-binary post-authentication tracing experiments.
- Actual released-binary syscall faults include checker/ candidate
  allocation and preparation, candidate write/seal/rehash,
  descriptor remap and distinct candidate exec failure.
- Captured-byte and sealed-FD guarantees do not establish protection
  against a compromised kernel, loader, process memory debugger or
  arbitrary hostile same-UID namespace manipulations. Release directory
  operations retain existing cooperative locking limitations.

## Verification

```sh
./r29n/verify.sh
```

436 inherited checks (76 replayed in verify mode against this new gate,
360 on frozen lifecycle components) plus 44 new groups (42 against
the released gate and two explicit test-only probe groups). Actual
authenticated RC1/RC2 stage, retain/restore, publish/resync, bootstrap
recovery, signed activation/upgrade/rekey/revocation/rollback and installed
Core execution, including ext4 and tmpfs. No production signing keys,
runtime probe, physical power-loss or desktop acceptance claim.
R29-M's public reproducible laboratory distribution key is still used;
it provides exact-profile lab verification, not independent production
authorization. Verifier itself must be trusted out of band.
