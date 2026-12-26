# R28-L fixed native dispatcher ABI (lab)

Executable: `dbes-control-run SELECTOR`. Linux x86-64, exactly one case-sensitive selector, no other arguments. FD0/1/2 must be open. The caller supplies private directories by already-open directory descriptors; no path argument is accepted.

| FD | Required for | Meaning |
|---|---|---|
| 3 | All selectors | R28-K detached control installation parent |
| 4 | All delegated selectors | Managed release parent |
| 5 | transition-*, author-* | Separate signed anchor directory |
| 6 | author-receive, author-check-output | Separate data destination directory |

Required directories must be owned by the current UID, mode 0700, mutually distinct and non-nested in both directions (descriptor inode/device ancestry, max 256 ascents). Additional inherited FDs are closed before verification. Use actual distinct directory descriptors, not duplicated or nested paths.

| Prefix | Selectors (append to prefix) | Delegated tool |
|---|---|---|
| none | verify, manifest | dispatcher only |
| rc2- | admit, stage, publish, inspect | native/dbes-deploy-rc2 |
| current- | admit, stage, publish, inspect, sync-published | native/dbes-deploy |
| recovery- | inventory, retain, restore | native/dbes-recovery |
| transition- | status, activate, upgrade, rollback, core-version, core-catalog, core-build, core-inspect, keyring-status, keyring-bootstrap, keyring-update, anchor-status | native/dbes-transition-11 |
| author- | build-v1, build-v2, inspect, patch, receive, check-output, active-state, authority-snapshot, catalog-v1, catalog-v2, abi-core.md, abi-r23a-ABI.md, abi-r23a-DEPENDENCIES.md, abi-r26a.md, abi-r26b.md, abi-r26c.md, abi-r26d.md, abi-r26e.md, abi-r26f.md, abi-r26g.md, abi-catalog-inventory, abi-services | author/dbes-author-lease |

`verify` emits exactly `VERIFIED f5051e35228122080bdbe66ae4dcc56154d776b3f2d72c2fedfa174e61968c58\n`; `manifest` emits exact pinned MANIFEST.json bytes. Both return 0 on success. Admission refusal returns 1 with no diagnostic data. If exec succeeds, downstream exit/output conventions are unchanged.

For the four admit/stage selectors, stdin is replaced with the exact independently re-read sealed bundled compressed archive at offset zero. Caller stdin is ignored. All other selectors retain stdin/stdout/stderr. Downstream FD3=managed, FD4=anchor if needed, FD5=output if needed. Environment is empty; argv[0] is fixed tool basename and argv[1] fixed command. All other descriptors are marked close-on-exec, including control descriptors and sealed image. No arbitrary executable/arguments, host scripts, shell or generated candidate execution.

## Verification and trust

1. Acquire separate shared nonblocking flock descriptions on control parent and final directory, refuse ambiguous staging. Verify five directories and 21 exact files: expected name count, owner, exact mode, regular file, single link, length and SHA-256; check before/after metadata and directory names/inodes/timestamps.
2. Re-read selected executable and hash again. Write exact bytes into executable memfd (MFD_EXEC plus sealing/CLOEXEC), chmod 0500, require all six seals (0x3f). For bundled stdin use non-executable sealed memfd (MFD_NOEXEC_SEAL); also require 0x3f.
3. Recheck anchored directory metadata/identity and absence of stage. Mark descriptors CLOEXEC, remap fixed authority and execveat(AT_EMPTY_PATH).
4. Locks cover the dispatch boundary only; R28-J downstream author authority has its own operation-lifetime lease. Other lifecycle commands retain original ABI/locks. Not a supervisor or hostile same-UID sandbox; nonselected member content can change after its scan under adversarial mutation. Cooperating managers must honor locks. Dynamic transition trusts OS loader/libsodium/libc. No guarantee against coordinated namespace/mount changes, malicious OS or synchronized rollback. Separately trusted detached dispatcher/bootstrap required: archive digest pinned, not separately signed.

See predecessor [R28-K ABI](../r28k/ABI.md), [R28-G](../r28g/ABI.md), [R28-H](../r28h/ABI.md), [R28-J](../r28j/ABI.md). Upstream package and authority formats are unchanged.
