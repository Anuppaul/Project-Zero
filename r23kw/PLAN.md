# R23-K-W — procfs-independent native lifecycle stage verification
Parent: 7a6e8e729cf41bc4f20e0cfae02159e9408c872f (KV).
- Preserve KD pathname CLI, canonical parser, fixed diagnostics, shared/exclusive directory lock, absolute deadline, status/activate/recover/rollback boundaries and publication/sync semantics.
- Exact installed R23-B/C checks remain; remove unused executable snapshots of these tools and instead seal/read back exact KT pinned executable. Pass held profile directory FD3, empty environment, no payload arguments or cwd change. No signed material modification.
- Replay frozen KA/KB/KC suites with KW test-only probes, four-way parity against KD and independent C -O0/-O3 using KT, real no-procfs chroot with genuine KV-created stages, syscall denial checks, sealed seed and held-FD probes.
- No signature library retirement for upstream admission, no modification of downstream launchers, no production/physical acceptance.
