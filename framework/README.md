# Universal Binary Generation Framework (PZ-BGF)

**Active research direction — 22 December 2026.** R5 neural-model training is paused, not canceled. All prior research is preserved in [historical evidence](../research/evidence/README.md). Working PZ-001 and PZ-002 native calculator artifacts remain the initial feasibility evidence.

## Native CLI track

[Standalone R6-A.1 release](native/README.md) · [Raw tests](native/results.tsv)

| Stage | Native feature | Status |
|---|---|---|
| R6-A.1 | CLI, file inspection and contract discovery | 41 checks passed |
| R6-A.2 | Byte record decoder | Planned |
| R6-A.3 | ELF structural validator | Planned |
| R6-A.4 | Embedded instruction dictionary | Planned |
| R6-A.5 | JSON parsing | Planned |
| R6-A.6 | MCP stdio | Planned |
| R6-A.7 | Cloud and desktop integration | Planned |
| R6-A.8 | Automatic configuration | Planned |

## Connect an existing host

[Installation and compatibility matrix](CONNECT.md) · [Attachment instructions](ATTACH.md). Desktop compatibility requires a native host smoke test in addition to SDK transport tests. R5 training stays paused.

## Goal

Use the reasoning of an existing AI to produce complete runnable machine-code applications directly through a portable protocol. The person talks to ChatGPT, Codex, Claude or another suitable AI/API in normal language. The AI plans the software and supplies exact machine-byte tokens; the framework decodes, validates, tests and reports. No source-language application compilation, assembler, linker, source-to-native translation or app-template assembly in the experimental native arm.

The project will initially target Linux x86-64 ELF and GTK system APIs, as proven usable by PZ-002. Existing OS libraries are allowed and disclosed; no application-specific shared runtime or cached complete app is allowed in the full-standalone arm.

| Phase | Milestone | Status |
|---|---|---|
| R6-A | Universal model-agnostic binary generation contract and attachment | Local stdio + JSON implemented, desktop acceptance pending |
| R6-B | Model-compatible dictionary and transport optimization | Planned |
| R6-C | Strict lossless writer, structural validation, sandbox and repair protocol | Planned |
| R6-D | Fresh complete PZ-002-style GUI app with existing AI and no source compiler | Planned |
| R6-E | Cross-model paired tests using actual provider usage when available | Planned |
| R6-F | Multiple unseen complex graphical apps | Planned |
| R6-G | Incremental binary updates, audit and debugging | Planned |
| R6-H | Larger software, scale limits and failure analysis | Planned |

## Attachments and adapters (design)

| Host | Proposed integration | Boundary |
|---|---|---|
| ChatGPT | Project instructions / attached specification and tool-capable adapter where available | Attachments alone do not grant filesystem or execution access. |
| Codex | Repository instructions plus local tool or MCP adapter | Local tools obey sandbox and permissions. |
| Claude | Project instructions / Claude Code or MCP adapter where available | Host support and permission requirements vary. |
| Generic API | System/developer instruction pack, JSON schema or tool calls, streaming response parser | Must support model output and usage telemetry; no assumption of custom-token vocabulary access. |
| Offline model | Same protocol through a local adapter | Native token-vocabulary integration is optional, not required. |

An attachment is the protocol, dictionary and target constraints, not executable access by itself. A tool-capable host needs an explicit authorized writer and sandbox. The shared local MCP adapter is available. Live provider verification remains open.

## Acceptance criteria

1. Native output is a full ELF byte stream specified by the model; decoder expands only literal dictionary tokens, exact byte pairs, bounded copies from the already-emitted stream and explicit zero runs.
2. No compiler or assembler invocation, generated high-level language, application-level template, bundled hidden runtime, automatic machine-code synthesis or post-generation semantic patching in the native arm.
3. All ABI fields, addresses, branches, instructions, data and relocations needed for the chosen output are supplied by the model. Structural validation may reject, never silently repair.
4. Independent functional tests, GUI test on a real or isolated desktop, byte hashes and failure traces are published.
5. Compare the same app specification against a C arm with equivalent access to libraries, test feedback and attempt budget. Measure actual provider prompt, reasoning (if exposed), completion and repair tokens; wall time to first valid executable; inference timing if exposed; materialization/compile time separately. Report unavailable values as unavailable. Include dictionary attachment/context cost, cache policy and all failed attempts.
6. Pre-register 30 paired runs, alternate order, pin model/version/settings where possible. No claim of universal token or speed savings until evidence supports it. Unseen algorithms and larger software require separate tests.

See [protocol design](PROTOCOL.md). These are design documents, not a completed implementation or proof of feasibility for arbitrary complexity.
