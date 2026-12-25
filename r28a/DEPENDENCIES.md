# Candidate dependency, ABI and licensing inventory
Linux x86-64 / 4 KiB pages; ELF ET_EXEC. Package contains exact original Project Zero components only. Native sizes are itemized in MANIFEST.json, categorized separately from host code, raw images, documentation and evidence. No Linux kernel, glibc, GTK, Xlib, libsodium, Python, MCP or Xorg binary is redistributed. No provider models, secrets, live authority records or public lab signing keys included.

| Subsystem | Runtime requirements / ABI | Declared dependencies not bundled |
|---|---|---|
| Native Core (1.0.0-lab) / SDK PZSDK01/PZCAT01 | Linux x86-64 syscalls, 4 KiB pages, executable sealed memfd, execveat, wait and standard descriptors | Linux kernel |
| Raw SHA/resolver/loader, static store/local-exchange, network images | Explicit SysV/standalone ABI; storage SSE4.2; bounded persistent private directory; local network uses 4 KiB page, connected local stream/socketpair | Linux kernel; no shared libraries in selected subset |
| R26-B services / NativeRelay | SysV caller-owned fds/buffers, read/write/pread/pwrite, monotonic clock, ppoll | Linux kernel |
| CLI example apps / NoteVault/NoteMirror | Native syscall ABI, pinned SDK paths, store SSE4.2; NoteMirror memfd/fork/wait4, close_range | Linux kernel |
| Inventory Tally v2 | Raw X11 core protocol, authorized stream and fixed font, SysV SDK services | X11 display server/font; no GUI shared library in app |
| Optional host direct CLI | Python standard library; native subprocesses, exact pinned Core/SDK | Python (tested 3.12); Python License |
| Optional MCP adapter | Actual MCP SDK 1.29.0; external transitive Python packages, existing legacy bridge and receiver | MCP SDK and dependencies; not redistributed; independent dependency lock/SBOM and license/security audit pending |
| External extraction/check/test | GNU tar/sha256sum; test runner Python, user/network/PID/mount namespaces, chroot; GUI test uses Xorg dummy, Xlib/XTest | Host utilities, Xorg, font and test libraries; not runtime app artifacts |

Project Zero root license map from parent: original software/machine bytes/scripts Apache-2.0; research narrative CC BY 4.0 where applicable; specific file notices take precedence. Exact parent LICENSE, NOTICE, license texts/map and brand policy retained; no project artwork bundled. Newly created candidate narrative docs use CC BY 4.0, packaging software Apache-2.0. No new license grant asserted for third-party software. External dependency names and declared license families are inventory, not a legal compliance certification. Full installed third-party Python transitive dependency and host distro audit remains separate production work.

Original R23-A profile and ABI/dependency docs are retained for provenance; only static standalone subset and raw images included (see per-file manifest). Authenticated lifecycle tools authority-handoff/cache/client/exchange/ping and signed records excluded; their glibc/libsodium/procfs and laboratory key restrictions remain as previously documented. R23-K-S deployer specifically pins KP archive, so cannot admit this new candidate without separate authorization/compatible verifier. No installer variant introduced.
