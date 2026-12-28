# Cooperative directory lease variants

Three separately named static literal x86-64 native variants preserve the corresponding frozen ABI and operation behavior, with a shared additional admission gate:
- dbes-leased-supervised-publish: R28-CF selector/FD contract, directory FD6.
- dbes-leased-receipt-quarantine: R28-CG capture|stage owner-quiescent, directory FD3, read-only candidate FD0.
- dbes-leased-receipt-confirm: R28-CG selector observed-exit|unknown-exit owner-quiescent, directory FD3, read-only final FD0.

Each validates directory mode 0700 and euid, saves directory device/inode, closes unrelated FDs as in frozen source, then **independently opens "."** using openat on admitted directory capability (O_RDONLY|O_DIRECTORY|O_NOFOLLOW|O_CLOEXEC). It checks reopened descriptor's dev/inode/owner/mode and calls flock(LOCK_EX|LOCK_NB). This is a directory-inode lock on a fresh open-file-description, not flock on the caller's possibly shared OFD and not a lockfile pathname. The lock FD is retained by the running parent until terminal exit. Lease is exclusive for writer, quarantine and confirmation alike; contention returns immediately. No unlinking or creation of lockfiles.

New exit 40: lease contention, no publication/quarantine mutation by this invocation. Exit 41: open/identity/flock error, no mutation by this invocation. All other exits retain predecessor meanings. Final-name identity check in confirmer occurs after lease admission; invalid arguments/FDs can still fail before contention is checked.

This is cooperative advisory exclusion: only participants using the leased variants (or independently locking the same directory inode) are serialized. Frozen unleased CF/CG, arbitrary programs and hostile same-UID writers do not honor it. It is not a mandatory lock, process-tree lease, crash-recovery protocol, cgroup or proof of system-wide quiescence. In writer, parent retains independently opened CLOEXEC FD over both owned phases; children close it at exec. Abnormal parent death may release lock before descendants stop; recovery owner-quiescent precondition still applies after abnormal exits and when any unleased process may exist. No automatic stale scavenging. Use on a local filesystem supporting flock; unsupported behavior fails closed. No power-loss, producer authenticity or production acceptance claim.
