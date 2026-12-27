# R28-BJ — Owner-local authorization and session evidence

External owner/reviewer tooling only, not a delivered native runtime.
The exact R28-BI desktop-session ELF and its native publisher, planner,
recovery, inspection and resync workflow remain unchanged. No compiler,
assembler or interpreter runs inside the delivered native workflow.

The earlier physical collector could reject multiple xauth lines even when
they encoded the same MIT cookie (including trailing whitespace / case).
This separate collector queries only the owner's existing local display
with the installed /usr/bin/xauth, bounds output/time, validates display
records, normalizes 16-byte cookies and requires one unique **value**.
No remote display, cookie printing, authorization modification, alternate
session search, elevated permissions or access-control bypass.

Eight reviewed ELF images are hash-checked, privately sealed and reopened
read-only before use. Explicit owner socket and directory grants bridge
into the existing native system. The two exact GUI row sequences, native
journal, both recovery evidence tiers and actual final report are checked.
A transfer-copy packet can pass portable byte/semantic verification but
cannot pass original inode-bound native plan and stored-inspector checks.

12 new test groups: generated real xauth query; duplicate normalization,
true ambiguity and malformed records; exact sealed images and real
execution; blocked owner flags; two actual private Xorg owner bridges with
descriptor restoration; native origin recheck, portable/reviewer challenge
and adversarial packet mutations. Test-only synthetic assertion exercises
schema in a temporary directory, is not a physical witness and never
published as acceptance evidence. Frozen R28-AB collector and all prior
release artifacts unchanged; no physical, hosted or production promotion.

Run ./r28bj/verify.sh in a private lab. --new-only skips frozen regression;
--require-external exits 3 after bounded checks. See [OWNER](OWNER.md)
and [PACKET](PACKET.md).
