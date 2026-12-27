# R28-BG native two-tier workflow ABI

`recovery-workflow.elf name token first-publication-name second-publication-name seconds`

Name and both publication names canonical 1..64-byte ASCII basenames;
token exact lowercase 64-hex canonical recovery intent; seconds
canonical 1..3600 decimal. FD1 blocking writable pipe; FD4 bundle,
FD5 authority, FD6 first publication, FD7 second publication: four
distinct readable owner directories without group/other write. FD8
explicit blocking O_RDONLY regular file, exact 46,205 bytes:
R28-BF SHA-256
`a989e9bed5997da03e635eb668d6a2d50fd1e32c1055d0f920124af3be0d6a32`.
No caller stdin or path fallback. Close unrelated FD9+; caller OFD
offset/flags unchanged (ordinary source atime may change).

Before starting any child, read FD8 with bounded pread (size+1 cap),
require exact size and hash of private copy, then seal verified bytes
(mask 15 and F_GET_SEALS check); close FD8 in this process. Seal
three embedded pinned R28-AS/AU/AV images. No runtime compiler,
assembler, shell, interpreter or arbitrary executable path. Native
execveat, private bounded nonblocking capture, actual owned-child
wait4, absolute monotonic deadline with cancellation and parent-death
guard; nested coordinators receive same seconds limit, parent retains
original absolute deadline.

1. Native R28-AS accepts name/token/seconds; capture full PZWSUP01
   (337..848 bytes) plus actual normal exit 0 or 10. Take exact
   trailing digest and actual raw wait as canonical context.
2. Seal captured bytes and rewind for R28-AU stdin; publish first
   envelope without replacement. Require actual matching normal exit
   and bounded canonical publication report.
3. Native R28-AV independently inspects first stored publication.
   Compare exact nested R28-AU report, name, canonical device/inode
   and exact stored length. Require actual matching normal exit.
4. Invoke exact sealed R28-BF from FD8 copy with name/token/actual
   first raw wait/first name/captured digest/observed device/inode/
   second name/seconds. Accept matching complete final BF canonical
   output with actual normal exit 0 or 10 and final name prefix; first
   non-success cannot become 0. First successful recovery may be
   followed by verified non-success at later resync. Recheck all four
   directory authorities before bounded splice/poll report delivery.

Return exact R28-BF final output, no additional envelope format.

| Exit | Meaning |
|---:|---|
| 0 | Complete checked native workflow with supervised success |
| 10 | Complete checked workflow with verified non-success |
| 1 | Invalid invocation, initial authority or source shape/access |
| 3 | Setup/I/O, changed authority or cleanup failure |
| 4 | Absolute deadline |
| 5 | First recovery supervisor failed |
| 6 | First publication failed (including existing name or uncertainty) |
| 7 | First independent inspection or report consistency failed |
| 8 | Second-tier coordinator failed or final report invalid |
| 9 | Pinned image length, exact read or digest mismatch |
| 14 | Final delivery failure |
| 130/143 | SIGINT/SIGTERM cancellation |

Stage errors collapse underlying child exit; can leave evidence or
have performed recovery/sync. A complete report without matching
normal exit is not completion. No rollback, unlink, rename or
automatic retry. Existing second publication can be discovered
after first publication has succeeded. Initial GUI and token
planning are not invoked. Explicit fresh admission needed after
uncertainty; the observed postpublication inode is not proof of
original publisher identity prior to inspection. No authenticated
caller intent provenance, atomic snapshot or exclusion of hostile
same-UID writers, no deadline guarantee in uninterruptible kernel
I/O, no physical power-loss survival, hosted or owner certification.
