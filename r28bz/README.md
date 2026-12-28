# R28-BZ — enforced native resource profiles and failure recovery

External same-host lab qualification, not a new product runtime or a native
resource supervisor. The reviewed frozen native dispatcher is launched
without a shell, with its fixed authority FDs, by external util-linux prlimit
which sets both kernel soft and hard limits before exec. Actual
/proc/PID/limits readbacks are captured in the owned dispatcher/sealed memfd
process, not inferred from requested arguments. Candidate images are never
executed. A fresh isolated R28-Q fixture is exact-verified after the trials.

Normal profile: RLIMIT_AS 64 MiB, RLIMIT_FSIZE 4 MiB, RLIMIT_NOFILE 512,
RLIMIT_CPU 2 seconds, RLIMIT_CORE 0. The native R28-J authority ABI requires
at least 203 FDs; the 512-FD normal envelope was selected accordingly.
The 1 MiB literal build and structural inspection succeed exactly.

| Fault profile | Actual exit | Captured stdout |
| --- | ---: | ---: |
| Address space 2 MiB | 127 | 0 bytes |
| Regular-file size 512 KiB | 8 | 0 bytes |
| File descriptor limit 128 | 1 | 0 bytes |
| Stalled input, 250 ms owned-child wall deadline | -9 (SIGKILL) | 0 bytes |

Negative profiles differ from the normal profile in only the named bound
(or the blocked input/deadline). Results record kernel readback on native
images and actual raw exit/output. They do not assert an exact failing
syscall or internal allocation identity. The file-size limit also applies to
intermediate regular/memfd writes, so a refusal with zero output is not proof
of a partial stdout write. The private captured failed output is discarded,
never published. Every failure is followed by exact successful bounded
rebuild and inspect, and the authority snapshot remains unchanged. Deadline
kills only the owned stalled child after observing a sealed native image;
this is not global process-tree or service supervision.

The 2-second CPU and zero core limits are observed settings, not qualified
exhaustion or crash-dump tests. No cgroup hard memory/whole-tree peak
available. RLIMIT_AS bounds virtual address space, not RSS. These are lab
profiles, not owner-approved production sizing or portable guarantees.
No managed environment changes, no frozen runtime modifications.

    ./r28bz/replay.sh /private/new-observation.json

verify.sh freshly replays the nine resource/recovery scenarios, validates
kernel readbacks, exact success/recovery identity and the original scope,
and runs offline tamper/overclaim refusal tests. Raw exit codes and sampled
image readback sets may vary on supported hosts; semantic recovery evidence
must match. No full historical regression or production acceptance claim.
