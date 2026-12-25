# R24-C — NoteVault, a persistent native application

[Specification](app/SPEC.md) · [Research](../research/R24-C.md) · [Frozen plan](PLAN.md)

NoteVault is a machine-byte-authored CLI that provides persistent versioned short notes, exact historical reads, and v2 deletion through the frozen R23-A static SDK. The native executable is 1,265 bytes (v2). It directly constructs PZTV1 requests and hands off via memfd and execve to the exact original store-commit/get/check/recover commands (7,336 B total); no runtime Python, C, assembler, shared libraries, or shell. The SDK requires Linux x86-64 and SSE4.2. The application trusts the SDK path provided by the operator; the external deployment helper pins its four component hashes.

## Run
From the repo root, choose a new dedicated private directory and use a trusted SDK installation. Sample setup (external Python only to unpack the original verified archive):

    python3 r24c/sdk.py /tmp/notevault-sdk
    mkdir -m 700 /tmp/notevault-data
    ./r24c/app/notevault-v2 /tmp/notevault-sdk /tmp/notevault-data put 1 42 "My first note"
    ./r24c/app/notevault-v2 /tmp/notevault-sdk /tmp/notevault-data get latest 42
    ./r24c/app/notevault-v2 /tmp/notevault-sdk /tmp/notevault-data delete 2 42
    ./r24c/app/notevault-v2 /tmp/notevault-sdk /tmp/notevault-data get 1 42

Each successful write advances exactly one generation. Historical note remains at generation 1 after deletion. Latest deleted/missing returns 4; invalid input/I/O 1; generation conflict 5; 2 uncertain publication requires recover/check before deciding whether to retry. The frontend limits generations to 1..256, so an attempted generation 257 is refused before invoking the SDK. Note values up to 240 bytes; argv cannot carry NUL. Explicit IDs are positive u64. Store capacity 256 generations; no compaction, encryption, listing or unrestricted concurrent writers. Existing SDK trust/namespace, CRC (not authentication) and physical durability limitations apply. No automatic data repair or rollback.

## Authoring workflow
The actual R24-B MCP SDK validates and explicitly saves the literal PZ-BGF/1 manifest; see r24b/README.md. No execution through MCP. Verify and grant execute permission only to an inspected artifact. External test harness runs exact reviewed fixtures in isolated no-library/no-procfs chroots. It exercises real SIGXFSZ partial pending writes and actual SIGKILL while the SDK waits for a directory lock. These are process interruption tests, not physical power loss or guaranteed post-rename crash behavior. strace/ptrace was denied in this environment, so syscall-boundary fault injection was not performed.

## Verify
Run ./r24c/verify.sh with Linux x86-64/SSE4.2, Python/MCP 1.29.0, GCC for comparison only, user/network/PID namespace and chroot support. The previous R24-A decoder and R24-B adapter are reused unchanged. Run python3 r24c/bench.py to regenerate matched timings. Provider model usage, external desktop client and physical hardware validation remain open.
