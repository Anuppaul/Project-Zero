# NoteVault v1 — frozen application contract
Linux x86-64; invocation: notevault SDK_BIN STORE_DIR COMMAND [arguments].
SDK_BIN is an explicit trusted absolute path to the pinned SDK bin directory (max 4000 bytes), STORE_DIR an existing dedicated private store. No implicit directory creation or command discovery. No shell. Commands:
- put GENERATION ID TEXT: write 0..240 bytes (argv bytes; no NUL possible) to positive u64 ID in a single-object transaction, generation 1..256.
- get GENERATION ID: exact stored bytes, no newline. Generation 1..256 or exact "latest".
- check: SDK validates store.
- recover: SDK discards pending and validates current.
IDs and generations canonical positive decimal, no leading zeros, overflow refused. Wrong command/arity/values returns 1 without mutation. SDK status passed through unchanged; 0 success, 1 invalid/I/O, 2 uncertain publication (recover and inspect before retry), 4 missing, 5 generation conflict, 6 capacity as supplied by SDK. No automatic retry, no text decoding, no listing or deletion in v1. SDK owns PZTV1 validation, generation, persistence, atomic replacement and recovery; fixed lab capacity and trusted-directory policy remain. 

## v2 maintenance request
After v1 acceptance (394 case groups), enable the preplanned delete GENERATION ID command using the existing SDK tombstone format. Preserve the same native command interface, existing on-disk format, and historical reads. No migration or data reset; verify v1 can still read its old revision after v2 deletion. The optional byte-layout branch was drafted before the v1 tests; v2 artifact generation and acceptance occur after v1 verification.
