# R28-BF native workflow coordinator ABI

`workflow-coordinator.elf name token historical-raw-status stored-name body-sha256 device inode publication-name seconds`

Canonical R28-AZ context, R28-BB publication basename (1..64 bytes),
seconds 1..3600 canonical unsigned decimal. FD1 blocking writable
pipe; FD4/5/6/7 distinct readable owner directories, no group/other
write. Inherited stdin ignored. No caller OFD flag changes. Close
unrelated FDs and use private CLOEXEC descriptors.

Seal four exact embedded native images into anonymous memfds (mask 15,
verified) before executing any. Use execveat, no external executable
path fallback, no arbitrary commands, empty environment. Capture via
bounded private nonblocking pipe and actual wait4 of each owned child,
absolute CLOCK_MONOTONIC deadline, signalfd for SIGINT/SIGTERM/SIGCHLD,
parent-death SIGKILL guard and bounded cleanup attempt.

1. R28-AZ receives canonical original context and seconds. Capture
   complete bounded PZRSSUP1 (465..1488 bytes) and actual normal exit
   0 or 10. Convert actual raw wait to canonical decimal; derive
   supervised body digest from exact captured trailing 32 bytes.
2. Seal exact captured bytes, rewind and pass as R28-BB stdin.
   R28-BB independently admits full content/context, publishes without
   replacement, checks ordered syncs and outputs canonical envelope
   report. Require actual normal exit equal to stage 1.
3. R28-BC independently inspects named publication. Require matching
   actual exit, canonical report framing, publication name, unsigned
   decimal device/inode, exact stored length and byte-identical nested
   R28-BB report. No trust in arbitrary externally supplied binaries.
4. R28-BD receives expected digest from stage 1 and device/inode
   from stage 3. Require actual matching normal exit and exact final
   R28-BD report (resync counters 2/2/2, exact same storage and nested
   report as stage 3). Recheck all four directory authorities and
   deliver complete R28-BD canonical output with bounded splice/poll.

| Exit | Meaning |
|---:|---|
| 0 | Complete checked workflow, supervised success |
| 10 | Complete checked workflow, supervised non-success (not recovery success) |
| 1 | Invalid invocation or initial authority |
| 3 | Setup, I/O, changed authority or cleanup failure |
| 4 | Absolute deadline |
| 5 | Supervisor stage failed admission or delivery |
| 6 | Publication stage failed (including existing name or uncertainty) |
| 7 | Independent stored inspection or report consistency failure |
| 8 | Final resync or final report consistency failure |
| 14 | Coordinator final report delivery failure |
| 130/143 | SIGINT/SIGTERM cancellation |

Stage errors collapse underlying child exit to coordinator stage code,
with no canonical final success report. Stage 1 may already perform
syncs before a later existing publication refusal. Failed stages,
deadline, cancellation or crash may leave checked or unchecked
evidence; do not infer absence or durability from failure. No
automatic retry, unlink, rename, recovery replay or rollback. Explicit
fresh admission needed after uncertainty. Full output without matching
normal coordinator exit is not completion.

The independent inspection pin identifies the inode observed after
publication, not proof of the publisher's original inode if same-byte
replacement occurs before inspection. Parent checks are ordered
observations, not hostile same-UID isolation or an atomic snapshot.
Deadline does not guarantee interruption of uninterruptible kernel I/O
or successful cleanup if the kernel fails. Caller historical context
and unkeyed digests are not authenticated provenance. Local lab
filesystem only, no physical durability, hosted/owner certification.
