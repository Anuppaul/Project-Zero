# R28-J — leased authenticated active authoring ABI

Linux x86-64, same R28-H public laboratory trust and frozen profile 2.
FD3 = owned private 0700 managed parent; FD4 = distinct owned private
0700 anchor. FD5 = owned private 0700 output directory for
`check-output` or `receive`, outside both managed subtrees.
The native manager independently reopens, verifies and obtains
nonblocking shared flock on parent and anchor, then shared active-root
lock, authenticates the effective keyring/anchor/state and verifies
the exact signed root inode, all 164 files and 42 directories and no
stage. Writer-side unchanged R28-H holds exclusive locks and fails
closed immediately while one or more shared leases exist.

All R28-I selectors and I/O formats are preserved except internal
implementation: no delegation to R27-B, which closed authority FDs
before tool execution. R28-J independently re-reads and checks the
selected exact frozen SDK or Core from the authenticated tree,
seals it in an executable memfd, sets only fixed arguments,
uses empty environment, marks all non-stdio FDs close-on-exec and
duplicates the three locked descriptions to reserved FDs 200–202
without CLOEXEC. The pinned selected tool retains them through its
process exit. No native supervisor, subprocess or candidate execution.
Receive uses FD5 for fchdir and the original fixed filename
`candidate`. All other file descriptors close on exec. Native
requirement: RLIMIT_NOFILE >=203; failure to obtain the required
descriptors is fail-closed. Kernel close_range CLOEXEC and executable
sealed memfd support required. No automatic lock stealing or lease
timeout in this native path.

| Selector | stdout/effect |
|---|---|
| active-state | 216 B exact effective release-signed state |
| authority-snapshot | 712 B: state (216), keyring (304), effective anchor (192), in that exact order |
| catalog-v1/v2, fixed ABI and service/inventory selectors | exact pinned bytes, as R28-I |
| build-v1/v2 | exact native SDK ELF for canonical catalog pin |
| inspect | raw native structural inspection report |
| patch | resulting exact ELF from explicit native patch |
| check-output | OUTPUT_OK newline |
| receive | native raw data-only write to FD5's candidate |
 
Admission refusal exit 1, no output; delegated tool preserves its
native exit semantics. Partial stdout on transport/write failure
is not a successful result. Data selectors hold the locks until
their writes/exit. An operation is authorized at native admission
and remains protected against cooperating lifecycle writers until
its execution exits. Multiple concurrent readers are allowed;
new writers are refused, not queued. A stalled native reader can
delay writers until it exits or is terminated. R28-H status is also
exclusive and can refuse under contention.

Optional Python host adds a per-call transaction: independently
open and take shared parent/anchor/root description leases across
the entire contract, build + inspect, validate, repair + two
inspects, or save + receive + final exclusive link. Every native
subcall authenticates again using duplicated anchored authority
descriptors. Output is descriptor-relative after validation.
Returned success contains `authority_generation`,
`authority_state_sha256`, `authority_snapshot_sha256`,
`authority_keyring_generation` and `authority_anchor_sequence`.
Snapshot receipts identify the exact native-authenticated bytes;
keyring rotation can change the receipt without changing state.
The lease ends after the logical function returns and cleanup runs,
before serialization or network delivery. Distinct API calls have
distinct transactions; no session-wide or cross-request lease.
Native invocation timeout in optional host is 30 seconds per
subcall, not a hard total transaction deadline.

Trusted kernel, loader, libsodium, frozen tools, local filesystem
flock semantics, host and cooperative lifecycle required. No promise
against malicious same-UID changes, path/mount races outside this
cooperative model, coordinated two-directory rollback, termination
of a remote host, or power-loss/physical crash durability. A process
death can leave temporary data-only output residue; no write into the
managed tree is intended. A save receipt is not structure or runtime
safety certification. Production custody, hosted model generation
and physical/actual Codex acceptance remain open.
