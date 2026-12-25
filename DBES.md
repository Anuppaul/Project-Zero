# Project Zero — Direct Binary Engineering System (DBES)

**DBES** is the official name for Project Zero's software engineering system. Its research objective is to enable AI and developers to author, inspect, maintain, verify, package and deploy native machine-code software directly, without a traditional compiler or assembler generating Project Zero's executable instructions.

## Product and component boundaries

| Name | Purpose |
| --- | --- |
| Project Zero DBES | The complete development and deployment system: native byte authoring/layout, binary inspection, reusable components, verification, execution, lifecycle management, and model-neutral AI integration. |
| Project Zero SDK | A versioned developer-facing kit within DBES: reusable binary components, stable ABIs, catalogs, authoring specifications, tools and verified examples. It lets application authors and AI reuse tested functionality instead of reauthoring all executable bytes. |
| Project Zero OS | A separate future operating system, researched and built after DBES production acceptance. Its architecture is not required to reproduce Linux, Windows or macOS. |

The SDK is not a competing product, a conventional compiler, a programming language, or the operating system. Existing Linux-based runtime and dependencies remain explicitly tracked. An SDK can provide native components, documented interfaces and external tooling; shipping a component does not establish a universal stable ABI or prove arbitrary application generation.

## SDK development contract

The intended SDK supplies:

- Reusable machine-code components and versioned binary interfaces, including storage, networking, execution and application/UI components as they are independently verified.
- Component catalogs, exact byte provenance, compatibility metadata and dependency records.
- Authoring, byte-layout/relocation, inspection and verification tools for interoperable application development.
- Packaging, authenticated admission, installation, lifecycle and recovery interfaces with independently verified acceptance evidence.
- Model-neutral specifications and examples for integration with AI clients.

Current priority: [R24 direct binary AI authoring and independent applications](research/R24-PLAN.md); freeze incremental installer variants. Current evidence: [R24-B actual SDK MCP integration](r24b/) validates and explicitly saves exact native artifacts via the R24-A receiver; ByteAudit v1/v2 independently tested. Hosted model and desktop client compatibility remain open. [R24-A native authoring](r24a/) provides a standalone 1,526-byte receiver and independent 806/877-byte LogCount versions, tested without shared libraries or procfs. Actual MCP SDK integration is verified; hosted model and desktop client validation are pending. Prior [R23-K-X guarded signed installation](r23kx/) integrates KV/KW without procfs, with inherited signature libraries. [R23-K-W native lifecycle verifier](r23kw/) removes procfs from status/activate/recover/rollback on existing signed stages without shared libraries. Guarded installation integration, downstream launch and upstream signature-library retirement remain open. [R23-K-V synchronized private-stage coordinator](r23kv/) removes procfs from synchronized private staging and recovery; retains KI transaction protocol and exact signed installed tools. Full lifecycle and signature-library retirement remain open. [R23-K-U isolated private-stage coordinator](r23ku/) removes procfs from private stage creation, retaining exact signed installed tools and inherited signature libraries; synchronized staging and downstream lifecycle migration remain open. [R23-K-T standalone FD-native profile verifier](r23kt/) removes procfs from the new verifier; frozen deployed pipeline integration and signature dependencies remain open. [R23-K-S deployment distribution 1.0.0](r23ks/dist/) combines KQ/KR in one static native deployer, with actual minimal chroot acceptance. The downstream frozen SDK signed lifecycle separately needs system loader/libc/libsodium and procfs, as documented in [R23-K-S evidence](research/R23-K-S.md). [R23-K-R native interrupted kit recovery](r23kr/) provides bounded read-only inventory and explicit identity-guarded no-replace retention/restoration without deletion or implicit publication. [R23-K-Q native staged kit installation](r23kq/) admits and explicitly publishes the exact KP lab archive without runtime external tools; interrupted residue recovery and production acceptance remain pending. [R23-K-P versioned lifecycle lab kit 1.0.0](r23kp/dist/) distributes the native interface, native verifier, capability/provenance manifest and existing public lab fixture separately from the frozen R23-A profile. [R23-K-O unified native SDK lifecycle interface](r23ko/) integrates existing lab lifecycle components without altering their ABIs. Additional evidence includes [R23-A laboratory SDK profile 1.0.0](research/R23-A.md), [frozen archive and reproduction](r23a/), and the later R23 lifecycle studies in the [roadmap](ROADMAP.md). The laboratory profile is an independently versioned, pinned bundle of selected byte-authored components; complete SDK, physical validation, production signing and universal AI integration remain open. Prior package names, ABIs, signed records, paths and research evidence are preserved.

## Research governance

The naming change does not change the [master goal](GOAL.md), direct-machine-byte constraints or production/OS acceptance gates. Historical use of “framework” or “Universal Binary Generation Framework” refers to earlier DBES research and remains intact. No new capability or completed research milestone is asserted by this documentation update.
