# R23-J-B path, generation and diagnostic contract

`launch-active PARENT GENERATION STAGE store-{check,commit,get,recover,snapshot} ABSOLUTE_STORAGE_DIR`

`launch-active PARENT GENERATION STAGE local-exchange {1.0|1.1} [a|b|f]`

PARENT is an existing absolute or relative directory (relative to caller's original cwd); openat2 refuses any symlink/magiclink crossing, including symlink/.. components. Parent must still be owner/mode 0700. Canonical getcwd, shared flock, stage inode/name and exact state checks unchanged. Storage must still be an existing **absolute** path without symlinks/magiclinks, disjoint from parent and its ancestors/descendants. A path sharing only a name prefix may be accepted. Trusted stable namespace; no bind-mount alias or hostile path-sandbox guarantee.

GENERATION ≤128 raw bytes: ASCII whitespace (space and 0x09–0x0d) at either end, optional literal +, ASCII digits with optional single underscores between digits, leading zeros permitted. Decimal value 1..2^63−1. Normalize into bounded stack digits; compare to exact canonical on-disk JSON. No Unicode digits/whitespace, sign minus, embedded spaces, repeated/end underscores, zero, overflow, more than 128 bytes, option/-- parsing. State format never normalized, remains I/J-A canonical. H differs intentionally on Unicode, generation length, argparse code 2 and symlink-resolved storage aliases; H lexical parent normalization can bypass a symlink/.. component J-B refuses. No claim of full H CLI parity.

Coordinator-local refusal exits 125 with best-effort one-line fixed stderr category:
- usage
- invalid generation or stage
- parent directory or lock
- committed identity or state
- unsupported selector or storage path
- stage or tool integrity
- profile verification
- native launch coordination

Prefix `active launch refused: `, trailing LF. Target timeout: 126, same prefix and `target timed out; effects may be committed`. No raw input/path/argument disclosure, stdout unchanged. Child setup refusal is silent (125); sealed launcher/target statuses/output passed unchanged, including target status 125 or 126; cannot disambiguate all child-local failures from target exits. Coordinator signals and shutdown unchanged. Diagnostics poll stderr with timeout 0, block SIGPIPE for closed-reader race, attempt one short write only if writable, ignore errors, no FD flags modified. No guarantee of delivery, atomic diagnostics, bounded write under a racing reader/writer or slow device. Existing general blocking lock and per-child deadline limitations remain.

All security, scope and dependency constraints of [I](../r23i/ABI.md) and [J-A](../r23ja/ABI.md) remain except these explicit compatibility/refusal changes. Same six-sealed native tool bytes and pinned immutable profile; same direct-child parent-death arm, parent mismatch refusal, signal reset/unblock and reap behavior. Not a general sandbox, atomic revocation, physical durability, production signing or framework release.
