# R23-K-M · Quarantine-aware installation inventory ABI (lab v2)
 
Invoke `inventory-native` with no arguments, FD3 an authorized open (or O_PATH) directory owned by euid and exactly 0700; stdin ignored, stdout/stderr open. Inherited FDs >=4 closed. Reopen parent with no-follow directory flags; acquire nonblocking **exclusive** flock (read-only operation, stronger observation guard against KI/KD cooperating writers). A live journal already owned by a KJ installer appears BUSY, not interpreted. Requires stable trusted namespace; KJ can progress between its KI/KD locks, so do not treat inventory as a global atomic history or use it to authorize deletion. Read operations can update filesystem atime. No explicit parent writes, stage execution, fsync, promotion, repair, cleanup or automatic retry. Reads use no-follow, nonblocking regular-file metadata checks before open and identity/metadata checks after open; arbitrary I/O is not hard-deadlined.
 
Exit 0 means a complete inventory including invalid/ambiguous records, not healthy installation. Exit 1 means refusal, contention, too many entries (256 maximum including ordinary nonreserved names), or report I/O failure. Require exit 0 and entire report length before interpreting. A write failure can leave a prefix. No diagnostic stderr. All fields little-endian; fixed zero-padded binary report; optional external `decode.py` renders human-readable JSON. Enumeration order, not sorting, is preserved.
 
## Header (256 bytes)
 
| Offset | Type | Meaning |
|---:|---|---|
| 0 | 8 bytes | PZKM002+NUL |
| 8 | u32 | State: 0 absent, 1 canonical, 2 invalid/unreadable |
| 12 | u32 | Record count 0..256 |
| 16 | u64 | Generation (0 absent or invalid) |
| 24 | u32 | Flags: bit 0 current name observed, bit 1 previous name observed, bit 2 ambiguity present |
| 28 | u32 | All non-dot top-level entries observed (includes ignored ordinary names) |
| 32 | 44 bytes | Current basename, zero if absent |
| 76 | 44 bytes | Previous basename, zero if absent |
| 120 | 136 bytes | Zero |
 
CANONICAL only means exact KD state grammar and regular metadata; current/previous must separately have matching VALID stage records. A nonempty header name whose observed bit is clear is missing. A matching name may still be an invalid file/symlink/partial stage. A missing state file is distinct from present empty or malformed state. No history or physical durability conclusion.
 
## Records (160 bytes each)
 
| Offset | Type | Meaning |
|---:|---|---|
| 0 | u32 | Kind: 1 stage, 2 live KJ, 3 done KJ, 4 recovered KJ, 5 KI work, 6 KI retired, 7 KI quarantine, 8 active pending, 9 unknown reserved, 10 KL retained quarantine |
| 4 | u32 | Status: 1 VALID, 2 UNIDENTIFIED (valid intent but no receipt, live/recovered only), 3 INVALID, 4 BUSY, 5 UNEXAMINED residue |
| 8 | u32 | Role, below |
| 12 | u32 | Kind-specific flags (see below) |
| 16 | u64 | Expected generation from validated intent; for kind 10, generation encoded in basename |
| 24 | 64 bytes | Recognized canonical ASCII basename, zero for unknown reserved |
| 88 | 44 bytes | Valid receipt basename or zero; for kind 10, derived original stage basename |
| 132 | 28 bytes | Zero |
 
Stage role: 1 CURRENT, 2 PREVIOUS, 3 RECEIPT_REFERENCED, 4 ORPHAN (unreferenced in observed canonical/absent state and valid receipts, no known ambiguity), 5 UNRESOLVED (invalid state or unreferenced with ambiguous residue). Role is independent of integrity. ORPHAN is observational, not safe-to-delete. Current/previous outrank receipt references. Valid receipt refers only to a name; matching stage integrity is independently verified. Journal role: 0 none, 1 observed current matches receipt and expected+1, 2 not matching observed current/generation, 3 unknown state. NOT_CURRENT_MATCH does not prove never activated. Journal stage-missing bit tests name presence, not integrity.
 
Journal records validate exact owned 0700 directory and nonblocking shared lock, exact owned 0600 single-link 64-byte intent, magic, parent/journal dev/ino and expected generation range, retired nonce suffix and exact 43-byte receipt name+LF. Unknown contents are not traversed; missing receipt for done is invalid. KI and pending residue explicitly UNEXAMINED; unknown reserved names suppressed (one record per entry, never echo unsafe values), ordinary names ignored. All such residue and invalid/busy/unidentified journals set ambiguity. This is not authenticated history against malicious same UID or full namespace restore.
 
Stage validation uses exact frozen lab catalog: 8 subdirectories and stage root all owned 0700, exact directory counts, all 33 files exact owner/mode/one link/size/content. Read-only comparison against independently pinned R23-A archive and R23-B/C tool bytes; no stage-provided code executed. This verifies the frozen lab profile only, not arbitrary future releases or production signatures.


## v2 retained correlation and compatibility

The v1 executable, output and semantics remain unchanged in r23kk. The optional external v2 decoder accepts both magic values; v1 consumers must explicitly reject v2, not reinterpret its records. The header and record lengths and offsets are unchanged. v2 adds kind 10 for exact names `.pz-kl-q-<32 lowercase hex>-<canonical decimal 0..9223372036854775807>`. Invalid names become unknown reserved kind 9 with suppressed name. Generation is parsed with checked signed-64-bit arithmetic. The original source basename is reconstructed, never followed as part of the retained integrity test.

Kind 10 flags (independent, combinable):
| Bit | Meaning |
|---:|---|
| 0 | Original stage name is present (regardless of integrity) |
| 1 | Another canonical retained basename has the same source nonce |
| 2 | Canonical current pointer refers to original name |
| 3 | Canonical previous pointer refers to original name |
| 4 | At least one validated journal receipt refers to original name |
| 5 | Encoded generation exceeds observed generation (zero if state absent) |
| 6 | State invalid, generation and active relationships unresolved |

Kind 10 status 1 means exact frozen stage bytes/metadata under the retained basename; 3 means invalid. Role 6 RETAINED_NO_LOCAL_CONFLICT means status 1 and zero kind-10 flags. Role 7 RETAINED_CONFLICTED means invalid or any flag. Role 6 does **not** mean history proven, safe to restore, or global ambiguity absent. The header ambiguity bit always applies to the entire report.

Stage flags: bit 0 at least one matching retained basename, bit 1 multiple matching retained basenames. Journal flags: bit 0 missing original stage entry (unchanged), bit 1 matching retained basename, bit 2 multiple retained basenames. Name match is not receipt authenticity or integrity; inspect associated records independently. A valid receipt with only a retained match still has missing original stage evidence. Header ambiguous if missing named current/previous, missing receipt stage, invalid stage or retained conflict, or any previous v1 unresolved evidence. All integrity and correlation passes finish before unreferenced stage role assignment, preventing enumeration-order-dependent orphan labels.

This is a conservative read-only namespace reconciliation, not an authenticated historical ledger. A same-UID adversary can fabricate a valid-looking retained name and exact bytes. No automatic restoration, removal, activation or promotion, no claim of physical crash persistence. Production signing, generalized catalogs and physical device tests remain open.
