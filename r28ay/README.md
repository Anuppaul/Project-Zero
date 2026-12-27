# R28-AY — Independent native resync outcome verification

Bounded cloud candidate: 5,381-byte static Linux x86-64 ELF,
direct literal machine bytes. Independently verifies the exact
R28-AX PZRSOUT1 record against explicit caller context and
caller-observed actual resync raw wait status. Does not read the
target, sync files, launch children or alter evidence.

28 groups: 18 native verification groups, four actual private
Xorg workflows and six installed native author groups. Includes
336 individual corruptions, 336 truncations, 1,344 enumerated
status/counter combinations, actual partial sync faults and an
actual complete receipt followed by SIGKILL.

See [ABI](ABI.md). Run ./r28ay/verify.sh in private lab;
--new-only skips frozen chain; --require-external exits 3 after
bounded verification. No external acceptance promotion.
