# Native authoring workflow (R25-E)
A self-contained static Linux x86-64 executable pz-flow chooses exact digest-pinned components and orchestrates four frozen native tools. See [catalog](catalog.json), [ABI](ABI.md), [research report](../research/R25-E.md).

From repository root (shell is only a caller):
```sh
ROOT="$PWD"
WORK=$(mktemp -d)
(cd "$WORK" && "$ROOT/r25e/pz-flow" < "$ROOT/r25e/fixtures/workflow.pzf" > updated.elf)
cmp "$WORK/updated.elf" r25e/fixtures/updated.elf
```
Check exit status before publishing output. The updated ELF is not automatically executed. The explicit fixture uses two components and changes the input to SHA-256 from version 1 to version 2. Independent tests validate application output and exact reverse workflow. The receiver's private scratch name must be absent, and caller must own/control the working directory. No atomic publication, hostile-directory isolation, signature/authenticity or arbitrary code safety claims. Requires memfd_create, seals and execveat on Linux.

Rebuild native bytes using python3 r25e/flow_layout.py /tmp/pz-flow; verify with sh r25e/verify.sh (Linux x86-64 namespace/chroot, Python, C comparator GCC/binutils). Benchmark with python3 r25e/bench.py (overwrites samples). Native runtime needs no Python/compiler/assembler or libraries.
