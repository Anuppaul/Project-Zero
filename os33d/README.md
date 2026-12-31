# R33-D native application catalog

R33-D extends [R33-C](../os33c/) on the record-native resident. The runtime,
interrupt dispatcher, manager and executable fixtures use literal x86-64
instruction bytes. Python lays out bytes and relocations, prepares test media,
signs test inputs externally and verifies QEMU observations. The guest does
its own lookup, import, policy checks, disk transactions, execution and cleanup.

## Native interfaces

The pinned manager in boot slot 1 presents capability object 4 in RCX and
its current epoch in RDX. The dispatcher authenticates the running slot,
actual root, record, generation and operation right. RAX selects the service.
RBX contains an unsigned ID, row index or exactly eight PZFS name bytes.
Ordinary runtime applications have no catalog or policy authority.

| INT 80h | Operation | Result |
| --- | --- | --- |
| 27h | Launch installed ID | First free runtime slot, or error if unavailable, revoked or rejected at load |
| 28h | Close slot with generation in RSI | Retirement and scrub before reuse |
| 2ah | Import from named PZFS descriptor | Verify and install, or replace a strictly older inactive version |
| 2bh | Remove inactive identity | Commit tombstone retaining version and storage bank |
| 2ch | Query by ID | State in RAX, version in RDX, effective SDK rights in R8 |
| 2dh | Apply root-signed policy from named descriptor | New epoch, immutable prior keys, persistent revocation |
| 2eh | Enumerate row 0–31 | Identity in RAX, state in RDX, version in R8 |

States 0/1/2/3 mean absent, installed, tombstone and revoked. A missing
ID returns -2. Other errors include -5 closed service, -11 full runtime
pool, -13 denied, -28 full catalog, -74 rejected input and -116 stale
version or epoch. Import and policy updates complete in the resident
address space between user slices. The requesting manager receives the
completion result before resuming.

## Storage and publication

The little-endian 2 MiB PZFS volume keeps its original namespace. A root
file of 32 bytes holds PZSRC004, start LBA, sector count and expected ID
or policy epoch (three u64 values). Native lookup and read select this
file. Only whole extents inside sectors 2400–4095 are accepted. The ATA
write allowlist excludes that region. Package sources may be placed at
any fitting sector there. The fixture builder supplies these files and
source extents before boot.

- Two catalog banks start at LBAs 192 and 208. Each has a 512-byte
  PZSEAL04 sector and eight body sectors. A zero seal marks an uncommitted
  bank. A nonzero inconsistent seal closes the service. Mount selects the
  latest valid generation and verifies the signed policy.
- The 4096-byte PZCAT004 body contains a 512-byte header with generation,
  2560-byte policy and 32 rows of eight u32 fields each. Fields are ID,
  version, SDK rights, key number, installed/tombstone state, package bank,
  RX length and entry offset. First-free allocation accepts nonzero u32 IDs.
  Tombstones retain their rows to preserve version floors.
- Row i has two 33-sector package extents at 256 + 66i and 289 + 66i.
  Import verifies the source, writes the alternate extent, flushes it,
  reads it back, checks the body hash and verifies the signature again.
  The inactive catalog seal is cleared and flushed, the candidate body is
  written and flushed, then the new seal is written and flushed. RAM
  publication follows the last flush. The seal carries generation, body
  FNV-1a and FNV-1a of its first 24 bytes. These hashes detect accidental
  corruption. Package and policy authentication use independent signatures.
- R33-C bank sectors remain untouched. This is a separate format with
  explicit re-import of signed v4 packages. There is no silent migration.

## Executable and trust model

Each PZAPP004 file has a 256-byte header, 16 KiB of segment storage and a
256-byte little-endian RSA-2048 PKCS#1 v1.5/SHA-256 signature over the
first 16,640 bytes. The header binds format 4, identity, SDK rights, RX
length, version, signer index, entry offset, RO and RW lengths, reserved
zero and three exact descriptors. Each descriptor names flags, relative
virtual address, file offset and memory size. Header and file padding must
be zero. The entry must lie inside the initialized RX range.

| Relative VA | Size | Mapping |
| --- | ---: | --- |
| 0x1000 | 4096 | Existing private SDK mailbox RW/NX |
| 0x3000 | 4096 | Private stack RW/NX |
| 0x4000 | 8192 | RX text, trap padding |
| 0x6000 | 4096 | Read-only constants, NX |
| 0x7000 | 4096 | Private initialized data and zero-filled tail, RW/NX |

The base is 0x8000000000. The supervisor removes write access from text
and constant aliases before publishing the user root. It verifies leaves,
revokes the root, flushes translations and scrubs all ten private pages
on retirement. Each launch reads the package again, authenticates it and
matches the signed fields to the row. The SDK mask is restricted to bits
0 and 2.

PZKEY004 has a 256-byte header (magic, u64 epoch, key count, revocation
bitmap, zero padding), eight 256-byte modulus slots, then a root signature
over the first 2304 bytes. The root is pinned in the resident. Signing
keys are append-only, distinct 2048-bit odd moduli, exponent 65537. Index
1 is bit 0. Only the newest unrevoked head key may authorize imports. A
revoked head blocks imports until a new key is appended. Older keys can
still authorize existing installed code until revoked. Every update must
advance exactly one epoch and retain every prior key and revocation.
Committed revocation retires affected running slots and cancels outstanding
restart choices before another user slice. An authorized higher version
signed by a new key can replace the revoked package.

## Reproduction

Run from the repository root with Python 3, cryptography, QEMU x86-64,
OVMF and the inherited lab environment. Q35 additionally uses the existing
os31o test tools, sbsign and virt-fw-vars. Use the QEMU, QEMU_DATA,
QEMU_MODULE_DIR, OVMF_CODE and OVMF_VARS environment variables as needed.

```sh
python os33d/vm_check.py
python os33d/boundary_check.py
python os33d/crash_check.py
python os33d/q35_check.py
python os33c/vm_check.py --live-upgrade
python os33d/repro_check.py
(cd os33d && sha256sum -c SHA256SUMS)
```

The public fixtures contain only public moduli and signatures. The
disposable firmware certificate is regenerated on each Q35 run. The
boot manager programs exercise the interface through different pinned
profiles. Changing profile swaps the PZFS boot fixture and input files,
preserving the committed regions. Same-image reboot and same-image
discovery are tested separately. See [results and limits](../research/R33-D.md).
