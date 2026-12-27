# R28-AJ — Guarded native session bundle recovery

[Candidate and verification](../r28aj/README.md) · [ABI](../r28aj/ABI.md) ·
[Recovery tests](../r28aj/tests.txt) · [Private Xorg](../r28aj/xorg.txt) ·
[Installed native author](../r28aj/author.txt).

R28-AI may leave a complete file after an uncertain post-link sync.
The new standalone native 6,533-byte resync executable checks caller-supplied
expected replay proof against independently recomputed bundle contents, pins
and checks the explicit directory and regular file identity, syncs file and
directory, rereads all bytes and rechecks identities. Never overwrites,
unlinks or creates a file. Frozen prior publisher/inspector unchanged.

| Evidence | Groups |
|---|---:|
| Recovery, corruption, faults and races | 30 |
| Actual private Xorg | 4 |
| Installed native author | 6 |
| Total | 40 |

Actual kernel fault/trap cases leave original bytes and inode unchanged;
subsequent retry succeeds. Five deterministic external mutation races use
kernel seccomp user notification at the directory fsync boundary.
Ptrace was blocked by host permission; no ptrace result claimed.
The expected proof binds exact canonical bytes but is not a signature or an
independent witness. Actual power-cut, physical owner workflow, hosted model,
accessibility and production filesystem acceptance remain open.
Next candidate: native publication/recovery handoff and independent expected
proof authority, avoiding circular trust in the suspect bundle.
