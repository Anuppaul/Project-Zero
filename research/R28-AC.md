# R28-AC — first external evidence gate: BLOCKED

**Not a completed milestone.** Actual current-host recheck performed on the
available managed Debian 13 sandbox; no owner-authorized external physical
host, provider evidence or independent wheel available. No native artifacts,
release archive, acceptance states or managed certificates changed.

| Gate | Current observation |
| --- | --- |
| Actual local display | AF_UNIX socket creation errno 1 in ordinary and private user/network namespace; actual external tests not run |
| Codex thread | Clean public-lab installation; 16 actual discovery groups (previously counted) pass, strict read-only thread blocked, exit 3; no fallback or model turns |
| Dependency RECORD | Actual fresh scan: 73 ELFs, 29 packages, 956/957 hash consistency, one certifi mismatch |
| Physical desktop | Debian 13 x86-64/4096, no local authorized X11; preflight exit 3, no actual hardware witness |

Fresh Codex, dependency, physical preflight reports each match frozen
evidence byte-for-byte. Fresh R28-AB new-only verification exited 0 and
matched its committed transcript SHA-256
8357a22343b631dd43e7d1d87a8750b0e05d84ada5f2c4dc016a16db74e9a430.
Full prior 2,993 supported groups were already verified at R28-AB; no new
passing acceptance groups, no fresh full recursive replay claimed.

## New evidence: read-only certificate discrepancy characterization

Installed certifi 2026.10.19 cacert.pem member is a symlink; actual resolved
file is the same inode and bytes as the system CA bundle. RECORD expects
238,856 bytes and observed file is 227,873 bytes, with different SHA-256.
Exact hashes and observations recorded in [recheck.json](../r28ac/recheck.json).
This explains the mismatch as observed filesystem identity/content, not who
created the link, whether authorized or whether independently supplied wheel
is clean. No locally built certifi wheel listed in pip cache. No external
wheel downloaded, no certificate or dependency modified. The gate remains
BLOCKED pending independent wheel/source and authorization review.

The external [recheck tool](../r28ac/recheck.py) reads bounded regular files,
denies symlinks except the explicit installed certifi/system bundle
observation, and never promotes. Eight diagnostic checks including strict
external status 3, FIFO, symlink, oversize, no overwrite and exact recheck
passed. [Verification transcript](../r28ac/verify.txt) SHA-256
47155fe39ab011b26bfc4bc878004fe189cb37f6f34e067ab8dec78ca5b71bfa.
These are diagnostic checks, not new acceptance group counts.

## Required owner action

Use [owner verification protocol](../r28ab/OWNER-PROTOCOL.md) on actual
authorized target environment. In particular run its physical Ubuntu
26.04 collector and local namespace tests, and actual supported Codex
read-only thread / independently reviewed dependency checks. Submit only
sanitized evidence, never real credentials, cookie, key, private logs or
production authority. R28-AC remains waiting for owner-authorized evidence
and separate independent review. DBES NOT_ACCEPTED, original OS NOT_STARTED,
no new speculative lab milestone to substitute for external evidence.

[Reproduction and limits](../r28ac/README.md).
