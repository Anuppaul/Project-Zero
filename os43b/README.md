# R43-B · vTPM 2.0 in QEMU

[Results](../research/R43-B.md) · [Counter bytes](counter.bin) · [Configuration](../os31o/vtpm.py) · [Checksums](SHA256SUMS)

The original R31-O probe now runs with a real software TPM attached to QEMU. The guest calls OVMF's EFI TCG2 protocol. The signed policy study reads the TPM family and counter definition before allowing an NV read or increment. The R43 desktop runs on the same host transport with its own OS and application indices.

## Start here

Use a private, disposable Linux x86-64 environment and the [R43 prerequisites](../os43/README.md). Run from the repository root. Enable Python assertions. The recorded host had QEMU 10.0.13, OVMF 4M, swtpm 0.7.1 and the lab-local libraries. The signed tests also require the matching Secure Boot firmware, sbsign, virt-fw-vars and the signing fixtures described in R43.

```sh
set -e
. vm-lab/env
python -B os43b/config43b.py
python -u -B os31o/tpm_vm_check.py --model tpm-tis
python -u -B os31o/tpm_vm_check.py --model tpm-crb
```

For an installed toolchain set QEMU, QEMU_DATA, OVMF_CODE, OVMF_VARS and SWTPM to the appropriate local paths. The helper supplies the extra swtpm library directory for the lab build. Neither a socket path nor a daemon started by the operator is required. Do not connect this lab to a physical TPM. The test index uses empty owner authorization. Each command creates fresh state, reuses it within that run and removes it on exit.

The standalone probe's default `--accel auto` tries a paused Q35 VM with KVM, checks the QMP result and reports a failed KVM initialization before selecting TCG. Require hardware acceleration explicitly on an equipped host with the following command. It fails on a host without working KVM.

```sh
python -u -B os31o/tpm_vm_check.py --accel kvm --model tpm-tis
```

Use `--accel tcg` to select software CPU emulation directly. Check the QMP records for both the accelerator state and the specific TPM model. The signed and desktop regression fixtures use TCG for their instruction and exception observations. They make no KVM claim.

## Run signed policy and desktop checks

```sh
python -B os43b/native43b.py
python -B os43b/cpu43b.py
python -u -B os43b/policy43b.py
python -u -B os43b/resident43b.py
```

The [policy test](policy43b.py) provisions a disposable NV counter from native EFI, checks a signed installation, rotation and revocation, and tests interrupted transitions on separate QEMU processes. It compares every target byte and checks swtpm state independently after the VM releases it. The two interruption images contain explicit stop points. The ordinary signed release manager and the [published adapter](native43b.py) contain none. The adapter is a linked code slice with the manager's register contract.

The [desktop test](resident43b.py) uses R43's paired recovery devices. It injects a failed storage barrier and exercises a cold retry, signed recovery, missing TPM and disk replay. Its disposable drive fixture uses local loopback. The vTPM channel itself is an unnamed socket pair. The desktop uses TPM-TIS after firmware handoff. The CRB results concern the EFI path only.

## Recheck saved evidence

```sh
sha256sum -c os31o/SHA256SUMS
(cd os43b && sha256sum -c SHA256SUMS)
python -B os43b/verify43b.py
python -B os43/repro43.py
```

[Verification](verify43b.py) compares rebuilt code and the saved observations. It checks disk equality groups, TPM progression, two interruption points, device counts and R43 release hash chains. Live tests produce different digests because each disposable signing identity, device pair and network session is independent. Run the historical COM2 regression separately with `python -u -B os31o/counter_vm.py`. No COM2 relay runs in the vTPM tests.
