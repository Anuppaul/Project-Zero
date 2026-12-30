# R31-N — Native authenticated release lifecycle (bounded VM)

Verified parent: `a2eaa35f9563226ae8e71ce8a89bc5af86f33d70`.

The guest is PE32+ x86-64 literal instruction bytes. SHA-256, strict RSA-2048 PKCS#1 v1.5 verification, root-signed trust selection, policy enforcement, block I/O and activation require no guest cryptographic library, compiler, assembler or interpreter. The offline native RSA signer is exercised on the host and separately in an actual QEMU/OVMF test guest with ephemeral live-only input; final independent QMP readback confirms all 256 input bytes zero after signing. Python performs byte/container placement, external key generation, testing and independent verification.

| Media | Mode | Operation |
|---|---:|---|
| deployment.img.gz | 0 | Boot authenticated authorized resident without disk writes |
| install.img.gz | 1 | Verify A-signed V1, install epoch1 and V1 |
| rotate.img.gz | 4 | Authenticate epoch2, enable A+B, prefer B |
| update.img.gz | 2 | Authenticate B-signed V2, write/flush/read back/activate |
| rollback.img.gz | 3 | Authenticate authorized previous release |
| revoke.img.gz | 5 | Authenticate epoch3 while V2 active, revoke A |

Fixed R31-L two 1,140,224-byte releases, 2MiB padded slots, 64MiB target. Policy records at LBA100003/4: signed 128-byte canonical header (epoch, mask, preferred key, IDs and SHA256 of both signer moduli), 256-byte LE RSA signature, 128 zero bytes. Allowed pairs (0,0), (1,0), (1,2), (3,2); malformed records fail closed. Root signature is verified before writes, alternate record flushed, read back exactly before committing memory state.

Only public keys/signatures ship; exact witness private keys were destroyed. New fixture generation calls native signing and independent host verification, requires explicitly chosen private directory. The bad-* media are negative fixtures, not production releases.

## Rebuild and qualify

From repository root with Python 3, cryptography, QEMU and OVMF (configure variables consumed by inherited os31l/vm_release.py, e.g. the lab's `. vm-lab/env`):

```sh
python os31n/build_n.py
sh os31n/verify.sh
```

All VM targets are disposable. Actual SDK app disk is attached as in R31-L. Raw EFI files are deterministic build outputs; compressed images ship.

Evidence: [crypto](crypto_check.log), [exact native signing](native_sign_check.log), [fresh signature generation](fresh_sign_check.log), [native signing VM](sign_vm_check.log), [authority](authority_cpu_check.log), [actual VM lifecycle](qualification.log), [VM crash](crash_check.log), [full inherited R31-M regression](inherited_check.log), [reproducibility](repro.log), [hashes](build_manifest.json), [independent audit](INDEPENDENT-AUDIT.md), [research](../research/R31-N.md).

## Limitations

Trusted manager/operation media and two pinned signer keys/releases only. This is NOT production Secure Boot or arbitrary release/key enrollment. Raw-media replay of an older authentic trust sector can restore a revoked signing key; no external monotonic anchor is available. The replay is an explicit open requirement. FNV release metadata detects damage, not authenticated selection. Tampered trust records fail closed (malformed/torn sector may cause unavailability). The offline signer is variable-time, not production key custody; physical power-loss, hardware qualification and hardened/blinded signing remain open.
