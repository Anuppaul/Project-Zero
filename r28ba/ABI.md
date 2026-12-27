# R28-BA inspection ABI

`supervised-resync-inspect.elf name token historical-raw-status stored-name body-sha256 device inode supervisor-raw-status`

Same canonical context arguments as R28-AY, except final raw wait
status is the caller-observed supervisor wait, not resync child wait.
FD0 readable blocking regular file/pipe; FD1 writable blocking pipe;
FD4/5/6 distinct owner-controlled readable directories (no group/other
write). Close other descriptors. No target opens, mutation, sync or
child launch. No interpreter or external executable.

Exact R28-AZ PZRSSUP1 (465..1488 bytes) plus EOF: header/version/size,
receipt size 336, verifier line length 1..1024, total length and exact
producer/verifier SHA-256 pins, unkeyed outer body SHA-256. Require
supported normal producer raw wait (0,3,7,8,9,10,13 shifted left 8),
verifier raw wait 0 for producer 0, else 2560. Compare caller-observed
supervisor raw wait 0 for producer 0, else 2560.

Independently validate embedded PZRSOUT1 magic, version, size, inner
SHA-256, names and padding, distinct directory identities, all phase
grammar and admitted historical/device checks from R28-AY. Match all
explicit expected context and held identities; producer raw status
must equal inner operation status shifted left 8. Recheck authorities.
Regenerate canonical R28-AY JSON from validated fields and compare
exact bytes/length, rather than trust or generally parse supplied JSON.

Report canonical JSON (newline-terminated): inspection
(supervised-resync-consistent), supervisor_wait_status,
verifier_wait_status, supervised_body_sha256, receipt (the reconstructed
R28-AY object). No report on handled failure; partial bytes possible
if final output write fails. Require exact report plus actual exit.

Exit 0 consistent successful operation, 10 consistent non-success
(including refusals); 1 invalid invocation/initial descriptors, 3
setup or I/O, 9 malformed or internally inconsistent envelope, 13
external context mismatch. Validation order may surface one of
multiple simultaneous errors. No timeout promised on blocking I/O.

Caller-provided observed status cannot be authenticated; SHA-256
checks consistency, not provenance or historical physical sync.
No current target-state, hostile same-UID protection, durable log,
physical owner or hosted acceptance claims.
