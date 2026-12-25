# R23-K-R exact kit residue recovery ABI (lab v1)

Linux x86-64 static native ELF. Exactly one command: `inventory`, `retain-0`, `retain-1`, `retain-2`, `restore-0`, `restore-1`, `restore-2`. FD0,1,2,3 open. FD3 is caller-owned mode-0700 parent directory (ordinary directory FD or O_PATH). Close inherited FDs >=4, reopen parent, acquire nonblocking exclusive flock used by KQ. No cwd paths, names from input, external commands or installed-code execution. No diagnosis on stderr. Exit 0 only after complete report/ack, exit 1 on refusal or uncertain failure. Output failure can follow a successful move.

## Fixed report
`inventory` ignores stdin; 168 bytes, little endian, magic `PZKR001\0` followed by five fixed 32-byte records, in order:
0. `.pz-kq-stage-1.0.0`
1. `project-zero-sdk-lifecycle-lab-1.0.0-linux-x86_64`
2. `.pz-kr-retained-0`
3. `.pz-kr-retained-1`
4. `.pz-kr-retained-2`

Each record: u32 status (0 absent, 1 exact, 2 unverified, 3 unsafe root); u32 zero; u64 device; u64 inode; u32 mode including type; u32 owner UID. Absent records all zero. A top-level lookup error outside ENOENT refuses the entire report; present roots with non-owned/non-0700/non-directory metadata are unsafe. An owned 0700 directory is EXACT only if all 11 canonical directory nodes have exact metadata/counts and all 15 files exact owner, mode, single link, size and independently pinned SHA-256, including the installed verifier. UNVERIFIED includes incomplete, invalid, unreadable or changed contents; it is not proof of corruption or prior KQ operation. Unknown extra files only invalidate counts; they are not traversed. Names outside the fixed five are ignored, not certified safe. Report is a current observation, not a history/durability certificate. It is bounded to five known trees and canonical reads; no unbounded recursion or arbitrary deadlines; reads can change atime.

## Explicit transfer
Provide exactly 16 bytes on stdin followed by EOF: the source record's device and inode fields in little-endian order (offset 8..23 within the record). Inventory reports them; external optional `decode.py --token INDEX` extracts them. Guard is only a root identity observation, not authentication, a content digest or generation; inode reuse and noncooperating same-UID changes can invalidate its meaning. Use a fresh report in a stable private namespace.

- Any unsafe fixed root or any final name blocks either transfer. Retain requires existing EXACT or UNVERIFIED stage and empty selected slot. Restore requires EXACT selected retained root and both stage and final absent; never restore incomplete/unverified content. All other slots may contain EXACT or UNVERIFIED residue. Three occupied slots prevent further retention; no eviction.
- Reopen source with no-follow directory flags and verify device, inode, mode and UID against report and token. For restoration revalidate all exact content under the held root. Recheck source identity, target absence and final absence immediately before a single same-parent renameat2 RENAME_NOREPLACE. Verify target identity and fsync parent before `RETAINED N\n` or `RESTORED N\n` (slot 0–2).
- No activation/publication, deletion, data rewriting, automatic retry, or repair. Retain preserves the original subtree as opaque evidence even if incomplete; restore moves the intact subtree back (not a second copy). Incomplete retention cannot be restored using this tool. A new KQ stage may proceed after retention. KQ publish remains a separate explicit action.
- A failure or death after rename may leave the new namespace state; inspect fresh inventory rather than blindly retry. Parent fsync requests rename durability, not recursive data fsync or physical power-loss proof. Contents are not a forensic snapshot; caller controls the quiescent namespace. A noncooperating same-UID actor can race checks; no protection from malicious mounts, inode reuse, rollback or hostile concurrent content edits. No production signatures or generalized installation formats.
