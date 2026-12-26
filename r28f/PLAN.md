# R28-F — current DBES candidate integration

Freeze prior RC2 and SDK 1.1.0 lab archive exact bytes; preserve the
complete RC2 installed tree in a separate compatibility subtree, not
a reinterpretation or upgrade of RC2 authority. Add the exact newer
SDK tree, R27-B current host transport and native CSV Profile v2 plus
explicit maintenance input. No production credentials, wheels, model,
compiler, assembler or mutation of prior authorized release.
The new 1.1.0-rc.1-lab candidate is distinct from 1.0.0 RC1/RC2.

Acceptance: deterministic canonical archive, independent pins, manifest
with every file/mode/directory and source provenance, no-replace
external extraction; native read-only exact-tree verifier with embedded
manifest/file identities (trusted out-of-band), FD3/private root,
fixed relative no-follow opens, file identity/digest/type/owner/mode
and exact entry counts; no candidate execution by verifier. Test
tampering for every member, directory, extra entries, symlink/hardlink,
wrong mode, lock, missing/corrupt input, no-library chroot. Clean native
selector/CLI/MCP on both package generations, all eleven current
request pairs, selected independent runtime apps, exact patches.
Record footprint including compatibility duplication, optional host
dependencies not bundled. Old R28/R29 activation remains pinned to
1.0.0 and must not authorize new candidate.
