# R33-E application execution and disk freshness

[VM results and scope](../research/R33-E.md) · [Parent interface](../os33d/) · [Architecture](../os31/TARGET-ARCHITECTURE.md)

All guest instructions are literal x86-64 bytes. The layout scripts place bytes, constants and relative references. The host prepares signed inputs and disposable VM devices and observes QMP, CPU traces, disk images and TPM responses. The guest executes the scheduler, loader, TPM driver, policy checks and transaction protocol. No compiler, assembler, host TPM relay or guest Python is involved.

## Runtime

Slots 0 and 1 remain the pinned worker and manager. The scheduler starts with a live bound of two. The resident reserves the lowest free slot in 2–7 and recomputes the bound after admission, retirement and fault handling. A hole in the middle can be reused without moving a survivor. The bound includes outstanding fault decisions. A separate peak records growth. Capacity is preallocated and the scheduler uses one CPU.

The R33-D INT 80h operations remain available. The manager now presents object 8 and its generation. Slots 0–7 have distinct capability records. The manager checks a launch return code before proceeding. Full capacity returns -11, stale close returns -13 and a closed registry returns -5. Release clears the task root before restoring writable supervisor aliases, invalidates translations and scrubs seven root/context pages and five extra pages per runtime slot.

### Signed v5 layout

Each 25,088-byte package occupies 49 sectors. The first 256 bytes start with PZAPP005 and ten little-endian u32 fields for format 5, identity, rights, RX length, version, signer, entry offset, RO length, RW length and zero. Three descriptors follow with permissions, relative VA, source and capacity. Remaining header and unused file bytes must be zero.

| Region | File offset | VA relative to 0x8000000000 | Bytes |
| --- | ---: | ---: | ---: |
| RX | 256 | 0x4000 | 16,384 |
| RO/NX | 16,640 | 0x8000 | 4,096 |
| RW/NX | 20,736 | 0x9000 | 4,096 |
| RSA-2048 signature | 24,832 | unmapped | 256 |

The entry must be inside declared RX. Unused RX bytes become INT3 traps. RW tails are zero. Signing uses the existing little-endian signature representation with PKCS#1 v1.5 and SHA-256. The PZKEY004 policy retains its eight immutable key positions. PZSRC005 descriptors name read-only staging extents from LBA 3400 through 4095. Stage signed v5 inputs on fresh media. The v4 format has a different layout and requires re-import.

### Disk and TPM

- Catalog banks begin at LBAs 192 and 208. Each has one PZSEAL05 sector and a ten-sector PZCAT005 body. The body contains generation at offset 8, previous NV digest at 16, signed policy at 512, 32 identity rows at 3072 and their 32-byte SHA-256 package digests at 4096.
- Each row has two package banks starting at LBA 256 + 98 × row and 49 sectors later. The last bank ends at 3391. Only the reserved bank ranges and inherited PZFS transaction sectors are writable.
- The supervisor temporarily maps locality 0 at physical 0xfed40000, submits TPM2_NV_Read and TPM2_NV_Extend through the TIS FIFO and removes the mapping. It checks tag, length, status, parameter size and the password-session trailer. There is no guest define, reset or fallback operation.
- The isolated lab provisions SHA-256 NV_EXTEND index 0x01505a35 once. Its first input is SHA256(ASCII R33E concatenated with the 256-byte little-endian policy root). Only the resulting pinned genesis permits an empty catalog.
- Write and verify the inactive package. Invalidate the alternate seal, flush, write and flush the body, then write and flush the new seal. Read back all eleven sectors. Check current NV, extend once with SHA256(body) and check the resulting SHA256(previous NV concatenated with SHA256(body)) before publishing. Ambiguous success closes the registry. Mount selects a matching bank even if a higher unextended generation exists. The sector checksum detects malformed records. The NV digest decides freshness.
- Each launch verifies the selected package digest and signature, the current policy and row fields before mapping executable bytes. Other packages are checked on admission. A stale or unavailable catalog leaves the pinned services available for diagnosis.

## Reproduction

Run from the repository root with Python 3, cryptography, QEMU x86-64, OVMF, swtpm and the inherited Project Zero lab dependencies. Set QEMU, QEMU_DATA, QEMU_MODULE_DIR, OVMF_CODE, OVMF_VARS and SWTPM for the local lab. The Q35 run also uses the existing os31o sbsign and virt-fw-vars fixtures. The TPM harness uses a connected socket pair passed directly to QEMU and swtpm. Each case uses temporary storage. Never point the disposable owner fixture at a physical TPM.

```sh
python -u os33e/vm_check.py
python -u os33e/lifecycle_check.py lifecycle
python -u os33e/lifecycle_check.py replay
python -u os33e/crash_check.py
python -u os33e/storage_check.py
python -u os33e/q35_check.py
python -u os33d/vm_check.py
python os33e/repro_check.py
(cd os33e && sha256sum -c SHA256SUMS)
```

The archived logs are read by repro_check.py. It checks repeated layout against the recorded EFI hashes, crash and replay evidence, and predecessor hashes. The enrolled Q35 certificate is ephemeral, so it compares the unsigned Q35 bytes and reconciles the signed boot hash within that run. The published public.json contains public moduli and fixture signatures only. Running fixtures.py directly creates a new test key set in an empty fixture directory and refuses to overwrite the archived one.
