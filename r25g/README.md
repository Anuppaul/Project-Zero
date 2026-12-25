# Project Zero DBES Core 1.0.0-lab
One self-contained native executable pz-core provides the frozen Core toolset. [Commands/ABI](ABI.md) · [Manifest](manifest.json) · [Acceptance report](../research/R25-G.md). No runtime shared libraries, Python, compiler, assembler, shell or procfs.

From repository root:
```sh
r25g/pz-core version
r25g/pz-core catalog
ROOT="$PWD"
WORK=$(mktemp -d)
(cd "$WORK" && "$ROOT/r25g/pz-core" build < "$ROOT/r25g/fixtures/forward.pzir" > streamdigest-v2)
cmp "$WORK/streamdigest-v2" r25g/fixtures/streamdigest-v2.elf
```

Check status before publishing. This command never runs the generated application. The test suite separately executes the reviewed StreamDigest v1, native-patched v2 and exact rollback in isolated environments. The initial v1 incorrectly rejects empty input; v2 repairs the defect and correctly hashes 0..65,536 bytes, with oversize refusal. The raw and represented forward/reverse requests are explicit evidence and no application is preselected by runtime. Native build requires exclusively controlled private work directory; normal scratch cleanup, no guarantee after kill or hostile access. Caller must authorize execution separately.

Verify with sh r25g/verify.sh (Linux x86-64, Python for external layout/verification and tests, namespace/chroot support). All eight native executables rebuilt and checked byte-for-byte. No C comparison or performance benchmark at this gate. Production SDK, universal AI integrations, independent applications, release and OS remain open.
