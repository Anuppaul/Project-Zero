# R23-K-O · Unified SDK lifecycle CLI (lab v1)

Linux x86-64 static native entry point `sdk-native`, FD3 is an already-authorized directory owned by effective UID with exact mode 0700 (read-only directory or O_PATH). Stdin/out/err open. No parent path argument; caller must explicitly supply authority. Exact case-sensitive command and argument count. No aliases, shell expansion, PATH lookup, implicit default, fallback, or extra arguments.

| Command | Arguments | Pinned component | Operation |
|---|---|---|---|
| install | EXPECTED | KJ | Signed lab record from stdin, explicit combined stage + activate |
| recover-install | none | KJ | Explicit journal recovery, no activation |
| status | none | KD | Observe committed state and verify current |
| recover-state | none | KD | Explicit pending-state recovery |
| activate | EXPECTED STAGE | KD | Explicit generation CAS activation |
| rollback | EXPECTED | KD | Explicit rollback CAS |
| inventory | none | KM | Read-only PZKM002 report |
| quarantine | EXPECTED STAGE | KL | Explicit guarded stage quarantine |
| inspect-quarantine | EXPECTED STAGE | KL | Pair-local read-only observation |
| restore | EXPECTED_CURRENT RETAINED | KN | Explicit guarded restoration |
| inspect-restore | RETAINED | KN | Pair-local read-only observation |

Payload syntax (canonical expected generation ranges, exact basenames, stdin record) and outputs/diagnostics/exit status are unchanged from the pinned [KD](../r23kd/ABI.md), [KJ](../r23kj/ABI.md), [KM](../r23km/ABI.md), [KL](../r23kl/ABI.md), [KN](../r23kn/ABI.md) contracts. Dispatcher checks exact command and arity; the selected component independently validates payload syntax and enforces its own mutation policy, locks, deadlines and authority. Install explicitly selects KJ's existing combined install-and-activate; no other operation implicitly activates. Inventory stdout is binary; external KM decoder is optional.

## Dispatch and authority

1. Validate selector and exact arity, open FDs 0..3, FD3 owner/type/mode using fstat.
2. Clear FD3 CLOEXEC, close inherited FDs >=4, for legacy KD only fchdir(FD3) and form its fixed parent argument `.`; close FD3 before KD exec. Other selected children receive FD3 unchanged.
3. Reconstruct selected pin in memfd with executable/sealing/CLOEXEC flags; write complete exact pinned prefix and (for KM/KL/KN) common exact suffix. Set mode 0500 and require F_ADD_SEALS/F_GET_SEALS mask 0x3f (seal, shrink, grow, write, future-write and exec). No filesystem executable lookup or temporary file. Child argv uses fixed component name, fixed operation tokens and original user payload, environment is empty.
4. execveat(AT_EMPTY_PATH) replaces the dispatcher in the **same PID**, preserving stdio streams and direct child exit/signal behavior. No hidden wrapper wait, extra process, output rewrite or retry. Underlying child may run its own native helpers as previously documented. Any pre-exec failure exits 1 silently; selected child exit codes and diagnostics pass through unchanged, including uncertain acknowledgements. Failure to create/seal/execute the memfd never falls back.

At layout time exact lengths and SHA-256 of all five child executables are pinned; all three large children share identical 173,631-byte suffix. The concatenated bytes are tested against independent original files via a separate stop-before-exec probe for each command. Production executable has no stop probe. Seals enforce immutable in-memory dispatch; they do not authenticate a maliciously substituted outer executable. No runtime hash of embedded data independently authenticates the wrapper.

## Boundaries

Linux kernel must support close_range, executable memfd and all six seals, execveat, and selected components' existing syscalls. Parent must be stable trusted caller-owned namespace; FD3 authorizes the object, not historical path provenance. No independent global wrapper lock; child policies are unchanged. No arbitrary-I/O whole-operation deadline, no new physical durability proof, production signing, generalized catalogs, or automatic deletion/promotion. Existing binaries and ABIs are preserved; this is a laboratory unified interface, not a completed full DBES or OS.
