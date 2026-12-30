# R31-N independent verification scope

This witness concerns the bounded two-release VM profile, not a production
secure-boot or anti-rollback certification.

## Independence

The external `verify_n.py` imports the independently authored R31-L disk
oracle and QEMU guest runner, not the R31-N release/trust byte emitters.
It uses the immutable public fixture records to derive expected complete
64 MiB target-disk bytes, validates RSA-2048/PKCS#1 v1.5/SHA-256 with the
host cryptography library, and verifies every target operation against the
expected exact byte delta. It independently reads the FAT32 cluster chain and
validates GPT, PE32+ section bounds/permissions, release bytes, and three levels
of SHA-256 for every media artifact. The observer requires positive serial
receipts and real resident execution (SDK services, privilege scheduling,
IPC, VGA pixel oracle and COM1 challenge) for boots, and verifies no resident
execution and no target writes for refusals.

`crash_n.py` uses production byte layout solely to resolve debug breakpoint
addresses, then witnesses actual CPL0 RIP and trust phase values at the
hardware breakpoints, SIGKILLs QEMU before orderly shutdown and independently
checks the exact persisted disk. It restarts a fresh guest on those bytes and
checks recovery/retry. It does not infer durability from the in-guest status
variable or from an unflushed physical device.

## Acceptance matrix

| Gate | Observable test |
| --- | --- |
| Root policy authenticity | Independent verification of all three 128-byte headers and their signatures; fingerprint and canonical padding checks |
| Payload authenticity | Independent verification of both full EFI payload signatures; reject wrong signer, modified signature, modified message |
| Installation | Native signed release and epoch-1 publication; exact target image oracle; actual resident v1 |
| Rotation | Native alternate trust copy publication, epoch 1 → 2; v1 stays bootable |
| Signed update | B denied before rotation; B admitted after rotation; exact release transaction and real resident v2 |
| Signed rollback | v2 → v1 accepted before revocation, v1 actual execution; repeat update v2 |
| Revocation | Refuse while A active; epoch 2 → 3 only while B active; B retains native execution; A rollback refused |
| Invalid operation media | Bad install/update release signature and bad rotation root signature rejected, full target unchanged |
| Disk corruption | Wrong signed-record placement, bad root signature, invalid padding, missing trust predecessor, corrupted B payload/body/padding, revoked A-only metadata replay rejected |
| Discovery | Duplicate identity targets and read-only target rejected; both target and operation media unchanged |
| Process loss | Nine live hardware-breakpoint/SIGKILL cutpoints: trust-only install, rotate, revoke after write/flush/readback, followed by fresh boot and retry/refusal |

## Explicit limits

- No independent trusted monotonic anchor: replaying an *authentic older
  signed trust record* into the same old writable sector can recreate a
  previously valid trust history. Arbitrary hostile raw-media modification
  is not equivalent to ordinary repeated/replayed signed operation media.
- Boot/operation-manager code is trusted. This profile does not authenticate
  replacement firmware, ESP bootloader or arbitrary privileged operation media.
- The two frozen EFI releases and three policy epochs are the bounded profile;
  arbitrary third-party release/key enrollment is not demonstrated.
- QEMU abrupt process loss does not establish physical storage power-loss or
  torn-sector guarantees. Side-channel resistance and owner HSM-backed key
  custody are not certified by fixture signing tests.

## Observed final-media result

The final immutable media were tested with QEMU 10.0.13 and OVMF. The
independent qualification and trust crash suite both exited **0**.

- All nine final medium images passed independent compressed/raw/EFI SHA-256,
  GPT/FAT32 and native PE layout/permission checks.
- 42 bounded actual VM cases: six accepted operations, 22 byte-preserving
  refusals, six successful resident boot probes (four full SDK oracles) and
  eight fail-closed boot probes.
- Nine actual trust-publication hardware-breakpoint/SIGKILL cutpoints passed
  (30 total crash-suite guest launches including setup, restart and retry).
- End-to-end median guest/operation wall times: accepted 3.978 s, refused
  3.460 s, successful boot 4.054 s. This is not a crypto-only benchmark.
- Separate two-guest **open blocker reproduction**: on a disposable final
  epoch-3 image, replaying the authentic older epoch-1 trust sector caused
  epoch-2 authorization, then a native rollback to A and actual A boot. This
  demonstrates that the implementation does not guarantee anti-replay against
  an attacker controlling raw disk sectors. An independent monotonic anchor
  remains mandatory for that property.

Evidence SHA-256:
- `qualification.log`: `d29165d720a21fa902d137c9ae7e09b60480b1ecece63b4df76f6617e3f6dfb4`
- `crash_check.log`: `da06bd139853f9c82139a09220c793524182027bc23dfe899c3fc1da217b5dd4`

## Fresh inherited regression

A fresh `sh os31m/verify.sh` with the same QEMU/OVMF VM environment and
unmodified inherited source completed exit **0**. This recursively reran
the preceding milestone verification scripts, including native resident,
SDK, isolation, device, filesystem, networking, GUI/app, release and
provisioning checks. R31-L passed all 16 actual release crash cutpoints;
R31-M passed all nine actual provisioning cutpoints, 35 native CPU cases
including 23 injected I/O failures, exact-sector resume/refusal, actual
firmware BlockIO write failure with the entire 64 MiB target unchanged, and
fresh native retry with normal transport.

Final `inherited_check.log`: 1,785 lines, 195,845 bytes, SHA-256
`377daf69680750151de8746512a25a3c4e09024a69df6b915c94f9079d6cc76b`.
