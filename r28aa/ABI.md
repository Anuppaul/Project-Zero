# Native admission receipt ABI v1 (Linux x86-64)

`receipt-publisher.elf summary|profile seconds output-name` retains R28-Z's
explicit fd0 cookie, fd3 authorized blocking display and fd4 directory
authority, canonical 1..3600 seconds, bounded children and no stdout/stderr.
Both exact raw wait statuses must be zero before admitting a report of 1..512
bytes. The only named publication is one canonical binary receipt, not a
separate report plus sidecar. The name rules, fd4 ownership/mode checks,
sealed children, private pipes, anonymous O_TMPFILE staging, exact 0600
mode, inode/device checks, fsync-before-link, no-replace linkat and post-link
file/directory fsync retain the [R28-Z ABI](../r28z/ABI.md).

All integer fields are unsigned 32-bit little endian. Total size 129..640 bytes.
No padding or trailing bytes permitted.

| Offset | Size | Value |
| ---: | ---: | --- |
| 0 | 8 | ASCII PZWRCP01 |
| 8 | 4 | Version 1 |
| 12 | 4 | 0 summary, 1 profile |
| 16 | 4 | Producer raw wait status, 0 |
| 20 | 4 | Consumer raw wait status, 0 |
| 24 | 4 | Exact embedded report length, 1..512 |
| 28 | 4 | Reserved, 0 |
| 32 | 32 | Raw SHA-256 of approved embedded Inventory Tally v7 |
| 64 | 32 | Raw SHA-256 of selected approved embedded consumer |
| 96 | 32 | Raw SHA-256 of unchanged report |
| 128 | variable | Exact report bytes |

Approved image identities: producer fd698d3da5f3a257a95de59b823c3ac95488ab46ba806d93138a20e295c47a82;
summary 7ae6bfe9e7505a8b7139afb02a1b9e27f87aebf896c72f154b271dd4fdfbdb4f;
profile aeae9a2f6247be282e4dd8500d60c8db5fb1d4b693cc0eb01937be1fa6491caf.
The publisher embeds the exact digest-pinned executable bytes and seals
them before exec; only after successful workflow does it emit the corresponding
constant identities and zero statuses. It uses exact frozen catalog ID 1
(SHA-256) over the report and validates the complete receipt before staging.

`receipt-publisher.elf resync output-name expected-lowercase-hex` requires
fd4 and exact canonical receipt bytes (258..1280 hex digits). Malformed hex
or arguments exit 1; syntactically valid hex but invalid receipt exits 9
before file access. Resync compares the supplied validated receipt against
exact existing bytes including EOF, mode/owner/device/inode/link count and
name, then syncs and rechecks identity; no mutation or replacement.

Publisher exit statuses as R28-Z: 0 success, 1 usage/authority, 3 setup/prelink
I/O/cleanup, 4 deadline, 5 producer failure, 6 consumer failure, 7 conflict,
8 postlink/sync uncertainty, 9 receipt/target mismatch, 130/143 prelink cancel.
Filesystem calls may block; no hard realtime or physical durability promise.

`receipt-inspect.elf` takes no arguments, reads stdin through EOF with a
641-byte cap (one-byte overflow probe), validates length, exact metadata,
approved identities and recomputed SHA-256; only then writes exact report to
stdout. Exit 0 complete output, 1 invalid record or args, 3 I/O or output
failure. On final output failure a partial output may remain. Caller owns I/O
deadline; blocking stdin/stdout can wait indefinitely. Does not inspect file
ownership/permissions or JSON semantics, does not open paths or execute apps.

## Trust boundary

Unkeyed receipt is integrity and local admission metadata, not a signature,
authenticated attestation, trusted timestamp, immutable audit log or proof
against a hostile same-UID actor. Anyone can construct a structurally valid
receipt with recomputed SHA-256 and pinned identities. Inspector validates
format/content, not who created it or whether a process actually ran.
Publisher records statuses only after both reaped successfully, not every GUI
click or attempted export. No self-hash of publisher or external authority
claim. Production and external acceptance require independent authenticated
evidence; the local receipt cannot promote those gates.
