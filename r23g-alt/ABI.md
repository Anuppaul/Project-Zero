# R23-G-ALT · laboratory active-stage reference contract

**Alternate only. Never operate canonical R23-G parent with this tool or vice versa. The same reserved pointer names have incompatible formats and lock policies.**

External single-threaded Python packaging orchestration; no new native instructions.
Commands with an existing trusted parent (absolute or relative, no symlinks in
resolved parent path; must be owner-only 0700):

- `python3 r23g-alt/lifecycle.py PARENT verify STAGE_NAME`: verify only, print verified.
- `... status`: read strict committed record and reverify active instance, or inactive.
- `... activate STAGE_NAME`: reject already active; verify current (if any) and
  candidate, sync candidate, publish new pair retaining former active as previous.
- `... rollback`: reverify and sync previous, swap pair; current may be corrupt.
  A corrupted previous is refused. Explicit reverse rollback is allowed.
- `... recover`: read committed record, reverify active (if any), validate pending
  metadata (if present), discard pending without promoting it, then sync parent.
  If committed target is corrupt or pending metadata invalid, fail closed and
  preserve pending for operator resolution. Nothing is auto-installed or executed.

STAGE_NAME is exactly `.pz-stage-` plus 32 lowercase hexadecimal characters,
not a path. Existing R23-F stages remain unchanged, no release-path reopen.
Root profile/tools directories and every directory: exact 0700 and owner/device
checks, expected namespace. R23-B verifies all 31 profile file hashes, modes,
types, lengths, link counts and directory inventory. Both staged tools are
independently rechecked against R23-F pinned SHA-256/length; only pinned verifier
bytes are executed from a six-sealed memfd via unchanged R23-F helper.
The launcher and application payloads are not run by lifecycle commands.
External bounded fd-relative owner/device/type/mode checks and (for candidate
publication/rollback) file fsync then recursive directory fsync then parent fsync.
Same-device test is not proof against same-device bind mounts. No arbitrary
directory traversal while validating malformed trees under specified trust model.

The managed persistent lock `.pz-active.lock` is owner 0600, regular, empty,
single-link. Every operation takes nonblocking exclusive flock; contention
fails closed; a newly created lock can remain even after failure. Exact
new lock and pending modes use temporary single-threaded umask 077 restored
after exclusive creation. Parent/ancestors and same-UID callers are stable,
trusted and cooperative; no adversarial concurrent namespace defense, no
threaded API contract. Only the lifecycle commands cooperate with the lock;
direct stage mutations can invalidate verification.

`.pz-active` is exact owner 0600 single-link bounded regular file. Canonical
ASCII bytes: `PZACT001\n<active-stage-name>\n<previous-stage-name-or->\n`
(no extra newline/field/trailing bytes); absent means no active stage.
Both names must pass strict grammar and differ, previous may be absent.
The record is explicitly NOT signed and not a monotonic version anchor.
A missing/malformed active record is not recovered from the pending contents.
`.pz-active.pending` is reserved for an uncommitted record and may be partial.
All non-recovery operations refuse when pending exists. Recovery permits a
bounded 0600 owner single-link regular pending of any content (up to 128 B)
and deletes only that reserved filename, never a stage. Insecure/unexpected
pending metadata requires operator intervention. Active and previous stage
instances are never automatically removed. Lifecycle is local to this parent.

Transition ordering: verify, sync stage, parent fsync, exclusive pending write,
pending fsync, atomic same-directory rename over active, parent fsync.
Rename is the laboratory process-death commit point. Failures before rename
leave old reference, may leave pending; failures after rename may have changed
reference even with nonzero exit; caller MUST recover/inspect instead of assuming
rollback or retrying blindly. CLI ordinary refusal/OS/subprocess errors exit 1,
syntax errors 2; uncatchable process death can leave pending, and stdout failure
can occur after commit. No promise of total I/O deadline, no power-loss simulation.
System filesystem/kernel guarantees required; fsync calls observed, physical
persistence and native production installer are not demonstrated.

Fixed 1.0.0 public test release only: activation changes which verified instance
is selected, not the release version. Authentication derives from fixed R23-F
pins and inherited signed admission, not a production signing chain or local
state authentication. No post-verification immutability, app execution isolation,
anti-rollback, distribution, global install, or physical desktop acceptance.
