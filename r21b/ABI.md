# R21-B native single-object publication ABI v1

Linux x86-64 System V calling convention, explicit borrowed input path
and descriptors. The host directory adapter is separate from the PZRF
record format and does not prescribe the eventual OS architecture.

| Entry | Arguments | Return EAX |
|---|---|---|
| .dC | RDI NUL-terminated directory path, ESI borrowed raw input fd | 0 acknowledged, 1 before rename failure, 2 uncertain publication |
| .dG | RDI directory path, RSI nonnull callback, RDX context | 0 valid complete, 1 error/rejection, 4 no current object |
| .dR | RDI directory path | 0 recovered and current valid, 1 error/invalid, 4 recovered empty |

.dC opens its own directory descriptor, locks its open-file description
with exclusive flock, closes all internally held descriptors and leaves
the caller's input fd open. .dG opens and validates a regular file on a
stable open descriptor; a concurrent rename never changes that inode.
Its callback contract is the existing R21-A .rV contract, so a valid prefix
may be emitted before subsequent invalid data is detected. It closes its
directory descriptor before invoking callbacks and closes snapshot after
the final callback/validation. .dR locks the directory while cleaning,
syncing and validating. Functions are synchronous; independent directory
paths can be operated on concurrently. Caller supplies valid pointers,
adequate stack (at least 17,440 bytes plus call frames), and nonnull
callback for .dG. The internal .zP encoder preserves PZRF v1 and coalesces
each header and payload into one contiguous write-all request.

## Dedicated directory and protocol

The directory must exist and itself have been durably created. Reserve
exactly two names: current.pzrf and .pz-pending. Do not write either by
other means, create hardlinks to them, rename the directory during use,
or share the directory with untrusted writers. All cooperating writers
and recovery use the same directory flock; no separate mutable lock file.
Linux local filesystem with atomic same-directory rename and working
file/directory fsync required. No remote filesystem or device guarantees.

1. Open directory without following its final symlink, lock exclusively.
2. Remove unpublished pending if it exists (never promote it).
3. Create pending exclusively, mode 0600, no symlink following.
4. Encode complete PZRF v1, including terminal frame.
5. fsync pending; close and check close result.
6. Rename pending over current in same directory (atomic visibility).
7. fsync directory (durability acknowledgement boundary).
8. Close directory (release lock) and report success.

Reader snapshots may observe the new complete inode immediately after
rename, even if the writer has not yet acknowledged durable success.
A crash before rename leaves old current (or none) and optionally pending.
A process crash after rename leaves new visible current. A machine power
loss before directory fsync acknowledgement may leave old or new, or no
current for an initial publication, subject to filesystem/device guarantees.
Recovery removes pending under the writer lock, fsyncs the directory,
then validates current. It never repairs a corrupt current or guesses
which generation should be committed; returns 1 if invalid.

## Errors and safety

| Status | Meaning |
|---|---|
| 0 | Commit's file and directory fsync both succeeded; or read/recover completed |
| 1 | Pre-rename failure (commit), I/O/validation failure, callback rejection or invalid invocation |
| 2 | Commit attempted rename but rename returned an error, or final directory fsync failed; outcome uncertain |
| 4 | No committed object on check/get/recover |

On 2 do not assume old or new, or blindly retry. Recover/check and inspect
the actual stored object before deciding. Ordinary pre-rename failures
attempt pending cleanup; cleanup failure or process termination can leave
pending. Next writer/recover discards it. Retry EINTR for open, flock,
unlink, read/write, fsync; do not retry close or rename. The latter is
conservatively classified uncertain on any reported error. SIGPIPE can
terminate a get writing to a closed pipe. Direct reads use O_NONBLOCK and
O_NOFOLLOW and require fstat regular file, preventing FIFO blocking; this
does not sandbox hostile paths or establish a security boundary.

CRC-32 remains accidental-corruption detection, not cryptographic
authentication. This is a single-object replacement protocol: no
multi-object transactions, write-ahead log, rollback history, encryption,
random access, garbage collection, authentication, or crash-consistent
creation of the directory itself. A successful commit acknowledges
observed fsync success, not proof against lying devices, hardware faults
or filesystem bugs. No real power-loss testing has been performed.
