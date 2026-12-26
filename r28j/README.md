# R28-J — operation-lifetime native authoring and host transactions

New literal native `dbes-author-lease` (65,712 B) authenticates
the same R28-H active profile and exact R28-F SDK/Core. It retains
shared parent/anchor/root locks in the selected sealed native
tool process until actual process exit. No existing deployment,
transition, R28-I gateway or R27-B tool was changed.

The optional versioned CLI/MCP adapter holds shared leases across
each complete logical operation, uses descriptor-relative output
publication, and returns a signed-authority snapshot identity and
generation receipt. Concurrent authoring operations can make
progress; competing R28-H state/keyring changes fail while any
lease exists. No session-wide lock and no input candidate execution.

[ABI](ABI.md) · [Research](../research/R28-J.md) ·
[Native cases](cases.csv) · [Host cases](host-cases.csv)

Run `./r28j/verify.sh` from the repository on Linux x86-64.
For already activated R28-H profile 2:

```sh
./r28j/dbes-author-lease authority-snapshot 3<"$parent" 4<"$anchor" > snapshot.bin
python3 -B r28j/author.py --parent "$parent" --anchor "$anchor" --version 2 contract
python3 -B r28j/server.py --parent "$parent" --anchor "$anchor" --out "$out"
```

The snapshot is 712 bytes, not a private signing key. Output
directory for save must be private 0700 outside both authorities.
Native executable requires Linux close_range CLOEXEC, memfd seals,
flock and RLIMIT_NOFILE >=203. Public lab trust only; cooperative
locks are not a hostile-host sandbox.
