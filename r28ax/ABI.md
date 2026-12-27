# R28-AX native resync outcome reporting ABI

`envelope-resync-outcome.elf name token raw-wait-status stored-name body-sha256 device inode`.
Invocation, descriptor authority, independent admission, guarded
file/directory sync and reread checks follow [R28-AW](../r28aw/ABI.md).
No change to original stored envelope, mode, timestamps in lab, or
namespace. No new target recovery or automatic cleanup.

After valid invocation, safe initial authorities and successful
close-range and signal setup, emit one fixed 336-byte little-endian
PZRSOUT1 receipt on blocking pipe/FIFO FD1 for handled outcomes.
Do not emit a receipt for malformed invocation/initial authority or
early setup failure. All outcome fields are self-reported native
observations or explicit caller expectations as indicated below.

| Offset | Bytes | Field |
|---:|---:|---|
| 0 | 8 | ASCII PZRSOUT1 |
| 8 | 4 | version 1 |
| 12 | 4 | record size 336 |
| 16 | 4 | operation status, matches normal process exit |
| 20 | 4 | admitted (0/1) |
| 24 | 4 | sync attempted (0..2) |
| 28 | 4 | sync completed (0..2) |
| 32 | 4 | sync checked (0..2) |
| 36 | 4 | caller expected historical supervisor raw wait status |
| 40 | 4 | recovery name length |
| 44 | 4 | stored basename length |
| 48 | 16 | observed FD4 device/inode (u64,u64) |
| 64 | 16 | observed FD5 device/inode (u64,u64) |
| 80 | 16 | observed FD6 device/inode (u64,u64) |
| 96 | 16 | caller expected stored device/inode (u64,u64) |
| 112 | 32 | caller expected original recovery token |
| 144 | 32 | caller expected envelope body SHA-256 |
| 176 | 64 | recovery basename, zero padded |
| 240 | 64 | stored basename, zero padded |
| 304 | 32 | SHA-256 of preceding 304 bytes |

Names/expectations in refusal records are **not** proof that matching
stored content existed. Initial directory identities are observed
preflight values, not guarantees that every subsequent observation
was unchanged. Historical raw wait status is caller-supplied,
not the actual wait status of this new resync process.

Counters set just before each sync, on normal successful sync
return, then after its full byte/metadata/authority checks. Admission
set after all pre-sync checks. In order (admitted, attempted,
completed, checked):

| Status | Valid phase tuples |
|---:|---|
| 0 or 10 | (1,2,2,2) |
| 3,7,9,13 | (0,0,0,0) |
| 8 | (0,0,0,0), (1,1,0,0), (1,1,1,0), (1,2,1,1), (1,2,2,1) |

Status 0 means successful historical recovery content resynced;
10 means non-success historical content resynced. 3 pre-sync I/O
failure; 7 absent; 8 changed or indeterminate or sync/check
uncertainty; 9 invalid shape/content; 13 expected context mismatch.
1 invalid invocation/initial authority, no receipt. Early setup
failure exit 3 no receipt. 14 receipt generation/delivery failure,
not a reliable operation result. No automatic retry.

Single exact 336-byte write; failure may expose partial bytes.
A complete receipt followed by SIGKILL is not normal completion.
Require exact framing, EOF, digest, semantic counters, expected
context and independently observed normal resync process exit.
Receipt is not authenticated, durable, or yet independently
verified by a new native verifier. No guarantee of I/O deadlines,
uncooperative exclusion, original publishing event, external
filesystem behavior or physical power-loss survival.
