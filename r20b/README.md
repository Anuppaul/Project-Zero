# R20-B · Minimal native CLI loader

[Study](../research/R20-B.md) · [ABI contract](contract.txt) · [Measurements](run/summary.csv) · [Raw triples](run/samples.csv)

`zero-cli` is an independent 16 KiB native x86-64 resolver derived from the frozen R11 binary. It emits CLI-only PZ9A ELF executables with a single direct shared-library dependency, libc. The SDK itself is syscall-only and needs no desktop libraries or compiler. The emitted executable uses the system x86-64 ELF interpreter and glibc 2.34+. Use the original R11 SDK for GTK applications.

```sh
cd Project-Zero
sha256sum -c r20b/SHA256SUMS
./r20b/zero-cli --contract
printf 123456789 | ./r20b/crc
printf 'a b\nc\n' | ./r20b/stats
bash r20b/verify.sh
```

Build a reviewed application using the existing R11 byte notation, imports, labels and state pages. Use a fresh output file; the resolver never executes the generated application.

```sh
printf ':E 31C0 C3\n' | ./r20b/zero-cli > /tmp/pz-cli-example
chmod +x /tmp/pz-cli-example
/tmp/pz-cli-example
```

| Status | Meaning |
|---|---|
| SDK 0 | CLI ELF emitted successfully |
| SDK 2 | Rejected input, GUI payload, or output failure |
| Application 3 | Runtime startup failure, such as an unresolved import |
| Application entry result | Passed to Linux exit_group |

Reproduction uses Python only to copy frozen literal bytes and metadata into the R11 SDK image. It does not assemble or compile instructions. The CLI resolver itself executes native machine instructions and is distributed as an executable. Existing R20 [streaming ABI](../r20/ABI.md) and payload layout are unchanged.

```sh
python3 r20b/materialize.py | cmp - r20b/zero-cli
bash r20b/build.sh crc | cmp - r20b/crc
python3 r20b/bench.py r20b/local-run
python3 r20b/summarize.py r20b/local-run/samples.csv
```

Use a fresh benchmark directory. The optional benchmark requires the conventional C compiler, GNU readelf and ldd; compilation is exclusively for the baseline. Inspect and run only trusted binaries in an isolated environment. The loader does not enforce a sandbox or validate arbitrary machine instructions. No GTK/SQLite symbols are preloaded, but a program could explicitly load additional dependencies at runtime. This study does not cover arbitrary user-issued native programs, physical Ubuntu or non-x86-64 Linux.
