# R26 — DBES functional completion after Core acceptance

Core 1.0.0-lab passed all seven frozen gates in R25-G. This is not the complete DBES. Proceed with functional acceptance before comparative C performance/optimization. Retain prior native SDK lifecycle and component evidence; do not restart installer variants without a concrete blocker.

## R26-A — lab verified: SDK stable ABI/catalog handoff
[Result and limitations](R26-A.md).
Inventory existing R23-A reusable native artifacts and their documented ABIs/versions/dependencies; distinguish callable byte components, standalone tools and host compatibility requirements. Extend practical Core-compatible SDK component selection beyond the two fixed Core catalog IDs using a bounded versioned native interface with exact trusted digest, target, ABI/version, permissions and explicit component bytes/relocations. Preserve existing PZFLOW1 compatibility; choose a new version if necessary. Verify at least one additional reusable native component with a real independent linked caller, strict incompatible target/version/digest/size/relocation refusal, deterministic byte output, isolated execution and documented component consumption. No opaque arbitrary-opcode inference, automatic execution or new compiler/assembler runtime. Use existing components where suitable and preserve provenance.

## R26-B — lab verified: native SDK service component contracts and consumption
Practical reusable bounded read/write/file I/O and monotonic event/time/error contracts, with explicit SysV ABI, resource authority and bounds. Inventory and reuse earlier proven storage/network components under their existing stand-alone contracts; do not reopen installer variants or duplicate verified store/transport algorithms. Exercise at least one real native caller using newly cataloged reusable service components through the verified selector/Core, independent expected behavior, invalid inputs and resource/error paths, deterministic builds and isolated execution. Preserve existing PZCAT01/PZSDK01/Core contracts. No new C comparative performance work.

[Result and limitations](R26-B.md). Six literal native SysV components (969 B total) extend the pinned R26-A catalog to 11 entries: bounded read/write/pread/pwrite, monotonic time and absolute-deadline fd wait. NativeRelay and independent probe (4,096 B ELF each) build byte-identically via the unchanged selector, pass strict Core inspection/representation, and exercise actual inherited file/pipe I/O, EOF/range/timeout/error handling, partial write and EINTR behavior. 150 case groups passed. No new C benchmark; storage/network integration remains next.

## R26-C — next executable task: existing storage/network native SDK integration
Reuse exact pinned R23-A standalone store and local-exchange tools under existing ABI, alongside catalog services as appropriate, in a practical machine-authored native consumer workflow. Define explicit process/FD authority, verify exact data round trips, invalid inputs, child failure and existing version compatibility; preserve R24-C persistent evidence and do not duplicate algorithms. No comparative benchmarks until functional acceptance.

## Remaining high-level functional gates (refine against verified evidence)
- SDK stable reusable component contracts and native consumption of time/event, storage, file/network and error handling where applicable; re-use frozen existing implementations rather than duplicate.
- Model-neutral authoring integration: actual supported client interaction, direct binary output, end-to-end author/verify/repair and documented unsupported hosts. No universal hosted-model claims from local simulation.
- Independent practical applications: resume R24-D GUI and remaining required CLI/storage/network acceptance; verify features rather than artificial microbenchmarks.
- Production DBES: dependency/licensing and threat-model audit, support/installation/status/rollback, accessibility and physical Ubuntu 26.04 evidence, signed release/reproducible acceptance. Hardware/credential blockers remain explicit.
- After functional DBES acceptance, final fair C/optimized C performance comparison and necessary optimization, with regression verification. Then original binary-authored OS is a separate program as specified in GOAL.md.
