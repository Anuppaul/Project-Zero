# R23-G frozen activation/recovery experiment

Parent R23-F main 04e221da2bc3836cee87c5b1262c5a81d34ae469.
Hypothesis: stage the fixed signed laboratory profile through R23-F, then reverify
its 33 files through pinned staged-tool identities and the unchanged R23-B native
verifier executing from a sealed memfd. A single atomic replace of a strict,
bounded active/previous record under the trusted 0700 parent can preserve a
coherent pair across process death. Retain every stage; never run applications as
part of activation. External Python packaging orchestration only, no new native
instruction bytes. Fixed release means two stages are different instances of the
same version, not version migration.

Contract: cooperative trusted owner-only stable parent and kernel/procfs; one
nonblocking exclusive advisory lock for lifecycle commands; no hostile same-UID
writer guarantee. Strict name-only stage identifiers and state format; no
symlinks, hardlinked state/tools, foreign ownership or nonregular files. Verify
candidate and existing active for activation; rollback verifies previous target
only, allowing recovery from a corrupted current tree. No automatic deletion of
stages. Stage sync (files then dirs), parent sync, exclusive pending record,
record sync, atomic rename and parent sync. Refuse stale pending until explicit
recover; recovery validates current committed target, discards valid-metadata
pending (never promotes it), and syncs parent. Failures after replace are
indeterminate to caller until recovery. No physical power-loss or cross-mount
guarantee; no production credentials/install/anti-rollback/immutability.

Acceptance: rerun R23-F suite; two complete repeated G suites. Exercise initial
activation, update, rollback and reverse rollback, damaged target/current,
every staged file mutation, wrong file/directory metadata, extra/missing entries,
invalid stage identifiers/state files, symlinks, FIFO, hard links, contention
and cleanup. Use real SIGKILL at deterministic test-only checkpoints before
pending, after partial pending write, after pending fsync, after rename, after
directory fsync: each for initial/update/rollback; verify exact old/new pair,
recovery and retained stage inventory. Inject sync/write/rename errors and
check ambiguous post-rename failure. Verify packaged functionality after
activation (140 assertions). Preserve negative results. Compare 2 x 30
alternately ordered fresh-process read-only reverify vs initial activation of
equivalent pre-staged trees (different scope; exclude staging and cleanup).
Record wall/user/system/RSS via wait4, native tool/host dependency footprint;
no physical results or token telemetry.
