# R28-AH — same-session native source capture

Distinct 24,965-byte literal-native supervisor candidate. Unlike R28-AG's
independently supplied CSV replay, it captures the actual stdout of the
admitted strict-v8 producer in the same supervised session. It waits for
capture EOF and raw producer status zero, seals those bytes into a private
memfd, rewinds it, and starts the exact selected consumer with that sealed
input. It then requires raw consumer status zero, validates the report using
the v3 semantic parser, independently recomputes metrics from the captured
source, and builds the exact R28-AG replay record.

Only after those gates does native code stage one sealed bundle and transfer
it to caller-granted pipe/FIFO stdout, using bounded nonblocking splice and
poll under the original absolute supervisor deadline. Publication to a regular
file/device/socket is refused before the GUI starts. The same session bundle
includes original source bytes, exact v3 receipt, and exact PZWRPL01 replay
record. No pathname opening, new runtime dependency, interpreter or compiler.

A 3,120-row test identified the existing SDK write_all component's 65,536-byte
single-call ceiling; the final candidate explicitly uses two bounded writes
when staging a larger bundle, and tests both modes at 3,120 plus rejection at
3,121. This does not change the SDK component or frozen releases.

The bundle is NOT an atomic durable published file or authenticated record.
Actual output cancellation after a positive prefix was tested; the caller
must discard all output on nonzero exit. No output before successful child,
source and semantic admission. The same-session assertion applies to this
reviewed supervisor execution, not an arbitrary caller-constructed bundle.
The raw CSV is included intentionally; protect it like source data. External
acceptance, physical desktop and production certification remain blocked/open.

## Replay

Run `./r28ah/verify.sh` from repository root. It requires existing native
authoring fixture, Python, chroot, user/network namespace, private Xorg,
restrictive seccomp and memfd sealing/splice support. Prior verification replays
by default. `--require-external` returns 3 because no external gate is promoted.
