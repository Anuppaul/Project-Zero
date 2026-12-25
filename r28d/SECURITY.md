# Actual lab threat and dependency boundaries
| Risk | Verified behavior or open gate |
|---|---|
| Archive/member substitution | R28-B independent pinned compressed/expanded bytes and exact 89-file/28-directory native verify; unchanged. |
| Stage/publication interruption | Prior lock/no-replace/fsync, actual SIGKILL and guarded recovery. Physical durability pending. |
| State tampering/replay | R28-C independent sealed lab HMAC, generation/identity checks; no external monotonic anchor; absent state bootstrap. |
| Host pathname substitution | R28-D reproduces startup-only legacy receiver gap; exact sealed snapshot per hardened request, real before-read refusal and after-seal original execution. |
| Model output | Fixed selectors, bounded framing, structural inspection only, no candidate execution via host, explicit save and no overwrite. |
| Resource authority | Owned private root/output FDs, mode/type/link checks, nofollow, fixed receiver cwd, no authority FDs on exec. Hostile caller/same-UID/mount/ancestor and privileged deployment outside declared scope. |
| ELF protection | 22 ELFs checked, no PT_INTERP/PT_DYNAMIC, W+X PT_LOAD or executable GNU stack. Fixed ET_EXEC not PIE; not proof of memory safety. |
| Dependencies | 29 installed MCP distributions, 47 active edges, 33 license-file references; 957 hashed RECORD observations, 956 match, one certifi/cacert.pem mismatch; 707 unhashed entries not attested. No independent trusted wheel hashes or vulnerability clearance. |
| Licensing | Frozen per-file provenance and license map; external declared metadata and license file hashes; no third-party packages redistributed. Legal compatibility review still open. |
| Compatibility | Actual Linux x86-64 CPython 3.12.16 direct -S CLI and MCP SDK 1.29.0 stdio; native gateway/SDK chroot. Physical Ubuntu/WM/Wayland/accessibility/hosted gates open. |
| Production trust | No production signing authority, two-version rollback, external monotonic anchor or clean dependency attestation. |

Observed certifi 2026.10.19 CA bundle differs from package RECORD digest/size; may reflect host customization. No trusted clean wheel/authority available. No cert data, actual modified bundle hash, credentials or private paths published. A separate clean dependency environment with independently trusted wheel hashes and intentional trust-store configuration is needed; do not modify managed CA file or infer compromise. Stdlib-only path does not need MCP/certifi. Real MCP operations passed despite installed pydantic-settings forward-reference warning; retain compatibility warning. Next actual successor candidate includes hardened host path, verifiable version transition/rollback with real versions.
