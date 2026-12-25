# R24 — Direct binary authoring to a working independent application
**Priority reset after R23-K-X**, following the master goal in [GOAL](../GOAL.md).

Problem: Project Zero has substantial reusable component, storage/network, verification and deployment evidence, but the primary user outcome is still missing: an AI can accept a new app specification, emit machine bytes directly, validate and run the result, then repair it with a repeatable workflow. Smaller installer variants do not establish this outcome. Freeze the completed R23 artifacts; only reopen their infrastructure when it demonstrably blocks this workflow or a release gate.

## R24-A — lab verified
[Actual result and limitations](R24-A.md). [R24-B actual MCP SDK protocol client integration and independent ByteAudit](R24-B.md) lab verified. [R24-C independent persistent NoteVault](R24-C.md) lab verified. R24-D independent practical GUI application remains pending after verified Core gates, SDK and AI integration. R25-A native layout and R25-B generalized segment/BSS layout are lab verified; R25-C native inspection and diagnostics lab verified; R25-D digest-bound maintenance lab verified; R25-E native component catalog/orchestration lab verified; R25-F lossless representation lab verified; R25-G integrated Core acceptance lab verified (7/7); R26-A SDK stable ABI/catalog handoff lab verified; R26-B native SDK services lab verified; R26-C storage/network integration lab verified; R27-A model-neutral AI authoring integration next. Defer new C comparisons and optimization until DBES functional acceptance.

### Original R24-A acceptance criteria
1. Build a standalone machine-code-authored lossless authoring tool for the existing PZ-BGF/1 record contract ([protocol](../framework/PROTOCOL.md)): literal hex h, zero run z and bounded backward copy c. Support an explicitly documented bounded native transport; any JSON/MCP adapter is host-side compatibility only, never chooses instructions. No compiler/assembler generates native instructions.
2. Strict bounds, canonical records, exact size, hash/structural evidence, exclusive output and failure-safe handling. No implicit execution. Reuse existing verified byte components where appropriate. Test exact equivalence with existing Python PZ-BGF reference, randomized valid/invalid inputs and short I/O. Keep C -O0/-O3 as matched comparator, not as runtime.
3. Freeze a genuinely new practical CLI application specification before authoring; model returns exact native-byte records, not C, Rust, assembly, or a high-level program interpreted by the tool. Decode, inspect and run in disposable isolated fixtures. Test functions including malformed input, a real repair or change request, and preserve exact artifact/record provenance. Do not count a hand-prebuilt app copied into a dictionary as model generation.
4. Report actual model output and measured artifact size/runtime; compare fair C implementations and equally reusable components. Provider token/time measurements only when available; do not infer from custom record IDs. A model invocation not observed is not counted. No claim of multi-client compatibility before testing.

## Main-goal sequence after R24-A
- **Independent practical applications:** CLI first, then GUI/storage/network apps with existing ABI reuse and maintenance; each with frozen requirements and fair baselines.
- **AI integration:** stable authoring/client contract, local tool adapter or MCP, real tests with available clients and bounded isolated execution/repair.
- **Production DBES:** resolve measured release blockers, physical Ubuntu 26.04 validation, installation/rollback/security/signing, dependency and ABI audits; retain outstanding gates (signature dependency retirement, downstream launch, trusted namespace, physical power-cut, accessibility) and address only by priority/necessity.
- **Project Zero OS:** original binary-authored architecture, VM boot and hardware/resource/application acceptance after DBES production gates, as [GOAL](../GOAL.md) requires.

No percentage complete is asserted; master completion requires the actual acceptance gates, not a count of infrastructure milestones.
