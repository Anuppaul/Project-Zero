# Project Zero DBES 1.0.0-rc.1-lab
Versioned Linux x86-64/4 KiB candidate, not production certification. Native Core/SDK and all reviewed app executables are exact machine-authored bytes from the identified parent commit, not rebuilt with a compiler. This bundle preserves original component paths for compatibility with the exact R27-A host adapter. No runtime Python or shared libraries for the included native ELF tools/apps; optional host CLI/MCP and external display server are separate dependencies.

## Verify and extract
Obtain the archive and external SHA256SUMS from an independently trusted release commit; check archive hash before extraction. Checksums are identity/integrity, not signatures. Use a fresh private directory, not an existing installation. From the archive download directory:
```sh
sha256sum -c SHA256SUMS
mkdir -m 700 dbes-install
tar -xzf project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64.tar.gz -C dbes-install --no-same-owner --same-permissions
cd dbes-install/project-zero-dbes-1.0.0-rc.1-lab-linux-x86_64
sha256sum -c SHA256SUMS
r25g/pz-core version
```
Archive verification and extraction are external deployment operations; the old R23-K-S deployer is exact KP-pinned and not compatible with this archive. No replacement/activation/rollback or production signature is claimed. Keep installation immutable; place work and artifact directories elsewhere. Installed SHA256SUMS covers exact file payload and MANIFEST.json; the archive pin additionally covers directory/file metadata and index. Use source R28-A external verifier for strict archive/tree checks.

## Native tools and examples
```sh
ROOT="$PWD"
PIN=b16fd3b7f97382f1c3526149be993acad084291d0792987bc1e5f52513b9243c
WORK=$(mktemp -d)
(cd "$WORK" && "$ROOT/r25g/pz-core" build < "$ROOT/r25g/fixtures/forward.pzir" > streamdigest)
cmp "$WORK/streamdigest" r25g/fixtures/streamdigest-v2.elf
r26a/pz-sdk "$PIN" < r27a/fixtures/v2.pzs > "$WORK/byte-tally"
cmp "$WORK/byte-tally" r27a/fixtures/v2.elf
r25g/pz-core inspect < "$WORK/byte-tally" > "$WORK/inspection"
printf 'one\ntwo\n' | r27a/fixtures/v2.elf | od -An -tu8
```
The last app outputs two little-endian u64 integers (byte and LF count); od is only an external display helper. No generated artifact is automatically executed. Reviewed native example executables are included: LogCount, ByteAudit, StreamDigest, ByteTally, NativeRelay, NoteVault, NoteMirror and Inventory Tally. See exact per-application ABI and MANIFEST.json. Only accepted v2 executables are included for versions with known older defects; v1 authoring requests and explicit patch records are maintenance evidence, not default executables.

### Storage and local exchange
The static R23-A subset is already provisioned under sdk/bin and sdk/lib. Use dedicated private stores, never the installed distribution:
```sh
mkdir -m 700 "$WORK/source" "$WORK/dest"
r24c/app/notevault-v2 "$ROOT/sdk/bin" "$WORK/source" put 1 42 'first note'
r24c/app/notevault-v2 "$ROOT/sdk/bin" "$WORK/source" get 1 42
```
NoteMirror uses existing SDK tools explicitly; see r26c/ABI.md. Network exchange is local pinned image only, not remote authority. Inventory Tally needs an authorized X11 connection; see r24d/ABI.md.

### Optional host adapters
```sh
python3 -BS r27a/author.py contract
python3 -BS r27a/author.py build r27a/fixtures/v2.pzs
```
The direct CLI uses Python standard library only; optional MCP uses r24b/requirements.txt (MCP 1.29.0) and r27a/server.py (launch Python with -B to avoid creating bytecode caches in the immutable installed tree) with a separate private --out directory. See r27a/ABI.md and HOSTS.md. No implicit candidate run or save. No provider credential or third-party runtime is bundled.

## Remaining gates
See DEPENDENCIES.md, RELEASE-GATES.md, LICENSE, NOTICE and licenses/README.md. Native runtime compatibility, production signing, release activation/rollback, physical Ubuntu, accessibility, durability and actual hosted provider/desktop support require separate evidence. C comparison and optimization deferred until functional DBES acceptance.
