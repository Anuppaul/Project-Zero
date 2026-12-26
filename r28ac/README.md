# R28-AC — external acceptance waiting for owner evidence

**Partial current-host triage; milestone BLOCKED, not completed.** No new
native runtime or production release. Baseline R28-AB
60d8aef2925223374a33a0f5fb36cde903adf845 is unchanged. Fresh actual
current-lab checks did not close any of the four blocked gates.

| Gate | Fresh observation | Required next action |
| --- | --- | --- |
| actual-local-display-path | AF_UNIX socket construction EPERM (1), ordinary and frozen private namespace | Authorized capable host, run exact R28-U local/path tests |
| codex-thread | 16 existing real discovery groups pass; actual read-only thread blocked by namespace/bwrap | Actual authorized supported Codex thread without sandbox bypass |
| dependency-record | 956/957 installed RECORD hashes verified; one certifi CA-bundle mismatch | Independent pinned wheel and authorized installation provenance review, clean separate environment |
| physical-desktop | Debian 13, x86-64, page 4096, no local X11; no physical witness | Owner-run Ubuntu 26.04 actual physical desktop with authorized local X11 |

The fresh dependency snapshot, Codex evidence, and physical preflight each
matched the frozen report byte-for-byte. R28-AB new-only verification also
matched its frozen transcript (90 previously counted groups). The full prior
2,993 supported groups were verified at R28-AB, not re-counted here.
No new passing acceptance group is claimed.

## Newly characterized discrepancy

The installed certifi 2026.10.19 RECORD member `certifi/cacert.pem` expects
238,856 bytes, SHA-256 50f79f98dac192b20dbf73f35c56f0b0c557ab267ff5199d1117cc1180b70785.
Actual file resolves through a symlink to the **same inode and bytes** as
`/etc/ssl/certs/ca-certificates.crt` (227,873 bytes, SHA-256
b67dce2c84359d6ba0b0ffbb980c819737cb6fc94aa85ead330ae1e957c69e69).
This directly explains the current RECORD byte mismatch. It does not establish
who made the link or authorization, independent wheel integrity, security
compromise or a clean dependency attestation. No certificate file, link,
system trust setting, package or managed environment was changed. Pip's local
wheel-cache listing yielded no locally built certifi wheel; no independent
wheel acquired or checked. Do not replace the cert bundle or bypass TLS.

[Current host recheck](recheck.json) is an observed lab diagnostic, not an
external receipt. The tool is external Python verification only and never
promotes a gate. Strict `--require-external` returns 3; no release acceptance.

## Reproduction

Verify source pins and artifacts, then `./r28ac/verify.sh`. This rechecks
the frozen diagnostic and prior new-only evidence. An environment variation
is not a failing external gate or an automatic promotion; collect separately
with the owner protocol.

Fresh reports, only from a private dedicated Project Zero workspace:

```sh
umask 077
mkdir -m 700 owner-recheck
python3 -B r28r/lab_setup.py "$PWD/owner-recheck/lab"
python3 -B r28r/codex-client.py --fixture "$PWD/owner-recheck/lab" --work "$PWD/owner-recheck/codex" --report "$PWD/owner-recheck/codex.json" --require-thread
python3 -B r28r/dependencies.py "$PWD/owner-recheck/lab" "$PWD/owner-recheck/dependency.json"
python3 -B r28ab/owner_desktop.py --packet "$PWD/owner-recheck/physical"
python3 -B r28ac/recheck.py --codex "$PWD/owner-recheck/codex.json" --dependency "$PWD/owner-recheck/dependency.json" --physical "$PWD/owner-recheck/physical/desktop.json" --out "$PWD/owner-recheck/recheck.json" --require-external
```

The no-witness physical probe is deliberately incapable of certifying
hardware. For actual acceptance follow [R28-AB owner protocol](../r28ab/OWNER-PROTOCOL.md)
with explicit owner authorization and independent review. Complete an actual
external gate before marking R28-AC complete. Never start original OS or
promote production based on this diagnostic.
