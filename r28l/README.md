# R28-L · Native verified control-plane dispatch

Static literal x86-64 ELF: 25,357 bytes, SHA-256 `972c55ad6dbcd9984b7f82af5c33958b9e195c247fbe387b8655aa6027b1d749`. No compiler/assembler, interpreter or native runtime library for the dispatcher. It is deliberately detached from R28-K's frozen digest-pinned archive.

Use only with a trusted copy of this dispatcher and the R28-K native bootstrap. For example, after R28-K stage/publish into a private control directory, use a shell only to establish caller descriptors:

```sh
./r28l/dbes-control-run verify 3<"$control"
./r28l/dbes-control-run manifest 3<"$control"
./r28l/dbes-control-run current-admit 3<"$control" 4<"$managed"
./r28l/dbes-control-run transition-status 3<"$control" 4<"$managed" 5<"$anchor"
```

No shell is invoked by the binary. Do not use production data or public lab signing identities as production keys. All 48 selectors are in [ABI.md](ABI.md). Host CLI/MCP remains R28-K's optional separate workflow, not routed through this dispatcher.

Reproduce from repository root: `./r28l/verify.sh`. External Python reconstructs bytes, validates ELF and runs signed oracle and fault tests; it is not runtime. Test evidence: 10 artifact, 68 isolated integration, 140 security/checkpoint groups (218 total). The tests use actual R28-K native installation in a minimal chroot, both unchanged payload archives, real signed transitions and executable sealing.

See [report](../research/R28-L.md), [dependencies](DEPENDENCIES.md), [plan](PLAN.md).
