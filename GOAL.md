# Project Zero — master research goal

Adopted 23 December 2026. Project Zero investigates whether AI can design, emit, maintain and ship practical software as native machine bytes rather than compiling source languages. The ultimate research deliverable is **Project Zero DBES (Direct Binary Engineering System)**, a production-ready system for direct native machine-code software engineering, and, after its release gates are met, an original binary-authored operating system that supports it. The [product and SDK boundaries](DBES.md) distinguish the complete DBES from its versioned developer-facing SDK and the separately scoped Project Zero OS.

## Constraints

- Linux x86-64 first; Ubuntu 26.04 physical desktop validation is distinct from virtual-display lab evidence.
- Author new executable instructions as machine bytes; no compiler or assembler for Project Zero executable code. Byte packing, layout, relocation, verification and external test/benchmark tools are permitted and must be identified. Compiling a conventional comparison program is allowed only to establish the baseline, not to generate Project Zero's binaries.
- Retain and label existing research (including failed experiments and paused R5 model training). Reusable runtime/library dependencies must be explicitly attributed and their installed/mapped footprint reported separately.
- Do not use Git CLI or GitHub Actions. Publish tested, incremental changes through the authorized GitHub connector, using `[skip ci]` and non-forced updates; verify the published commit. Never publish secrets or private machine information.
- AI token efficiency and generation speed are secondary to functional correctness, reliability, maintainability and genuinely useful applications. Separate model-reported token counts from offline tokenizer counts; distinguish generation, local decoding/layout, compilation (baseline) and end-to-end times. Missing instrumentation is an open measurement, not a zero.
- Do not claim universal generation, production readiness, native portability, benchmark wins or hardware support without evidence.

## Research sequence and release gates

| Phase | Work | Evidence required |
| --- | --- | --- |
| 1 — R18 onward | Optimize search and process churn; compare against R16 with matched workloads. | Functional parity, input-to-result latency, CPU/RAM/startup, repeated runs, refresh/timing checks; physical desktop evidence separately tracked. |
| 2 — native SDK | Stable binary ABI, component catalog, event loop, persistent state, file/network interfaces, error handling, relocation and binary inspection. | Versioned ABI, reproducible artifact hashes, independent native fixtures, malformed input/negative tests, dependency and licensing inventory. |
| 3 — independent apps | Build previously unseen applications across GUI, CLI, storage, and networking workloads; add maintenance/repair tasks. | Frozen requirements and baselines; test all specified functions; measure executable/dependency size, startup, memory and CPU; record all attempts, failures, and repairs. |
| 4 — universal AI integration | Single native tool distribution, model-neutral instructions, optional local decoder, reusable components; host adapters as compatibility requires. | Actual tests with supported clients, documented unsupported hosts, safe isolated execution, end-to-end generation and recovery. Compare fair source baselines using matched reuse and actual model telemetry where available. |
| 5 — production release | Packaging, ABI/version compatibility, update/rollback, input validation, security boundary, documentation, release signing/checksums, accessibility, physical Linux validation. | All release-blocking regressions resolved; independently rerunnable acceptance suite, threat model, audited dependency/licensing record, installation and recovery tests; explicit supported platforms and limitations. |
| 6 — Project Zero OS | Original binary-authored x86-64 operating system; architecture selected after Phase 5, not constrained to conventional OS models. | Boot in a VM; memory management/protection, asynchronous hardware events, work scheduling, execution isolation, resource-access interfaces, durable storage, device support, input/display, applications, networking, security, updates and recovery tested incrementally. Provide a documented native runtime/compatibility layer and run the actual Project Zero apps under it. Hardware support and production claims require separate evidence. |

The OS is a separate final research program, not a promise that Linux ELF binaries run unchanged on a new kernel. Determine the compatibility strategy and supported hardware explicitly. Begin with isolated virtual machines and disposable disk images; do not overwrite host disks or boot settings.

## Independent OS architecture principle

The OS must not be required to reproduce Linux, Windows or macOS architecture,
kernel organization, process model, syscall interface or filesystem model.
Investigate original binary-first alternatives and select by evidence.
Hardware protection, resource arbitration and reliable operation remain
mandatory outcomes regardless of architecture. See [OS direction](architecture/OS-DIRECTION.md).
Early host-side component research does not constitute a bootable OS.

## Operating procedure

1. Read the current main branch, roadmap and last verified evidence. Select the highest-value unfinished, bounded milestone (initially R18).
2. Record a measurable hypothesis, frozen baseline, acceptance criteria and scope before changing binary bytes.
3. Implement, validate byte provenance and run correctness, performance and failure tests. Test in an isolated environment. Keep raw measurements, environment metadata and reproducible commands.
4. Add a distinct research report, concise visual-first README/table updates, research index, roadmap and changelog entry. Retain old artifacts and publish negative results and limitations.
5. Publish only verified changes with a checked non-forced GitHub update; record the result and next milestone. If unavailable, preserve the evidence and report the blocker without fabricating a push or result.
6. Resume from repository state on the next iteration. Stop advancing a blocked gate until its prerequisites are resolved; independent safe work may continue. Ask for human input only where credentials, hardware, permission, or an explicit scope decision make it necessary.

## Starting state

R17 lab evidence is published in [research/R17.md](research/R17.md); R18 is proposed in [ROADMAP.md](ROADMAP.md). R17 found 8.426% CPU while typing in one interaction window and 1.064% during churn at 256 extra idle processes. R16's separate Apps trials remained below 1% CPU and 500 ms startup. These are laboratory measurements, not physical Ubuntu desktop guarantees.

Completion is evidence-based, not a fixed deadline or a predetermined number of applications. The goal is finished only after both DBES and the separately scoped operating-system acceptance gates are met. Progress must never be represented as continuous execution or completed release when the environment, access, or evidence does not support that claim.
