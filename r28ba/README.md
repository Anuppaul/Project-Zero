# R28-BA — Independent native supervised resync envelope inspection

6,149-byte direct literal Linux x86-64 static candidate. Independently
validates exact PZRSSUP1 envelope including both pinned executable
digests, both child raw statuses, inner record, canonical verifier
report reconstructed from the record, three held directory authorities,
expected context and caller-observed actual supervisor raw wait status.
No process launch, target reads or filesystem mutation.

29 candidate groups: 19 native inspection, four actual private Xorg,
six installed native author. Every actual envelope byte flip/truncation,
all 336 embedded receipt byte flips with rehashed outer digest, every
inner JSON byte flip with rehashed outer digest, 1,344 status/counter
tuples, actual partial sync failures and post-envelope supervisor
SIGKILL. [ABI](ABI.md).

Run ./r28ba/verify.sh in private lab; --new-only skips frozen chain;
--require-external exits 3 after bounded verification.
