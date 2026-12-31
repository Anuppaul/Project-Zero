# R31-O — bounded authenticated boot, resident SDK and TPM groundwork

Verified parent R31-N: `1e3de42c1dcf03e980d31b2f93cc5addde40dbc2`. R31-O remains open. All guest runtime logic is literal x86-64; Python performs external layout, signing/verification adapters, test orchestration and independent oracles.

## R43-B vTPM integration

[QEMU results](../research/R43-B.md) · [Reproduction](../os43b/README.md) · [Configuration](vtpm.py) · [TIS log](tpm_vm_check.log) · [CRB log](../os43b/crb.log)

The original EFI counter probe now uses an inherited socket pair. The signed policy study uses direct EFI TCG2 submissions with native family and NV definition checks. The older COM2 experiment remains independently runnable. Its transport limitations below describe that earlier run.

## R31-O-C counter and signed policy experiment

See the [policy transaction study](../research/R31-O-C.md) and [Q35 VM results](counter_vm.log). Test only on disposable media. This lab uses temporary custom Secure Boot keys, a preinitialized counter at 1, single-writer policy changes and an external COM2 device fixture backed by libtpms. No production keys, authenticated enrollment, or positive TCG2 VM claim. The historical R31-O-B media and tests keep their original behavior.

The native parser now requires the correct password-session response attribute. The old all-zero synthetic trailer and previous parser results are superseded. No historical report should be treated as positive firmware TPM evidence.

Run the following from the lab root after the environment setup below. Python assertions must be enabled. The complete guest policy logic is direct x86-64. Python prepares test inputs, provides external test devices, and checks the results.

```sh
. vm-lab/env
python -B os31o/tpm_cpu_check.py
python -B os31o/anchor_select_check.py
python -B os31o/counter_cpu_check.py
python -B os31o/counter_abi_check.py
python -B os31o/counter_bench.py
python -u -B os31o/counter_vm.py
sha256sum -c os31o/SHA256SUMS
```

## R31-O-A historical checks

- `secure_chain.py`: direct-byte loader checks UEFI SecureBoot=1 and SetupMode=0 via GetVariable, verifies an exact child image using the R31-N native RSA-2048/SHA-256 verifier, then invokes firmware LoadImage and StartImage. Custom-key OVMF secure boot is enabled in a disposable VM; the firmware trust keys are not a production trust root.
- `secure_vm_check.py`: five actual Q35/SMM VM cases: valid signed loader/child; invalid native child signature denied; unsigned child refused by firmware despite a valid native signature; disabled Secure Boot refused by loader; unsigned outer image never observed executing in the enrolled VM. The host uses external sbsign and virt-fw-vars to prepare standard PE signatures/variable images; exact child signatures are produced by native R31-N signing and independently checked.
- `manager_o.py`: R31-N release manager copied with a native SecureBoot/SetupMode check before block I/O, no edit to R31-N binaries. `secure_release_vm.py`: Q35/SMM VM release transactions with two exact, newly firmware-signed R31-K/L resident images, fresh root and A/B test keys, independent full-disk byte oracle; six accepted and three refusal transactions. The older pc/PIIX profile yielded no terminal serial receipt with secure firmware. Separate real resident probes for both versions observed the authenticated manager version receipt but not certified native SDK readiness on q35. Do not infer resident SDK readiness from a manager version receipt.
- `tpm_probe.py`: native EFI TCG2 LocateProtocol/SubmitCommand and fixed disposable NV counter commands; 137 CPU parser cases with the R31-O-C correction. `epoch_gate.py`: 144 actual CPU epoch predicate cases; requires independently authenticated counter. Not connected to the manager.
- `tpm_model_check.py`: actual external libtpms engine counter 1 -> 2, permanent state reload -> 2; not a positive guest VM. Missing TPM negative actual guest refused.
- [The original socket-path attempt](tcg2_retry.log) failed. [The updated test](tpm_vm_check.py) passed cold vTPM reads using an inherited control connection.

## Reproduce

Configure QEMU/OVMF as for R31-N. Example from the lab checkout root (external tools only):
```sh
cd vm-lab
python fetch.py swtpm swtpm-libs libtpms0 python3-virt-firmware python3-pefile python3-importlib-resources sbsigntool
cd ..
. vm-lab/env
python os31o/tpm_cpu_check.py
python os31o/epoch_cpu_check.py
python os31o/tpm_model_check.py
python os31o/secure_vm_check.py
python os31o/secure_release_vm.py
export LD_LIBRARY_PATH="$LD_LIBRARY_PATH:$PWD/vm-lab/root/usr/lib/x86_64-linux-gnu/swtpm"
export SWTPM="$PWD/vm-lab/root/usr/bin/swtpm"
python os31o/tpm_vm_check.py
```

The package setup above is lab-local; an equivalent authorized host installation may be used. TPM tests must use disposable emulator state only. Empty owner authorization and fixed test index are lab-only, not production provisioning. Temporary signing keys are not committed.

See [VM boot evidence](secure_vm_check.log), [release transactions](secure_release_vm.log), [CPU regression](cpu_regression.log), [vTPM results](tpm_vm_check.log), [socket preflight](socket_preflight.log), [legacy profile blocker](secure_release_pc_blocked.log), [research](../research/R31-O-A.md).

## R31-O-B verified Q35 compatibility

The original PCI inventory rejected the attached PIIX3 because the secondary
IDETIM enable bit was clear. `pci_q35.py` adds bounded literal-byte initialization:
unique eligible PIIX3 only, exact Q35/ICH9 identifiers, already enabled PCI I/O,
all 256 functions scanned; set just the secondary timing word enable bit and
verify the full register, restore original CF8. No historical release binaries
are modified. `resident_q35.py` lays out the two native resident binaries.
`pci_q35_vm.py` signs and actually boots both through the existing authenticated
release manager: full SDK oracle, independent live PCI timing check, nine full
disk exact transactions, absent/ambiguous failure before ATA.
`pci_legacy_vm.py` runs the unchanged legacy PC profile with the new emitter
and full SDK oracle; existing timing is preserved.
See [R31-O-B](../research/R31-O-B.md), [VM evidence](pci_q35_vm.log), [legacy evidence](pci_legacy_vm.log), [unsigned build hashes](pci_q35_build.log).

```sh
. vm-lab/env
python os31o/resident_q35.py /tmp/pz-q35
python os31o/pci_q35_vm.py
python os31o/pci_legacy_vm.py
```

## Still open

The QEMU tests establish persistence of disposable TPM state, signed policy selection and interrupted counter transitions. Authenticated device enrollment, production key custody, joint disk and vTPM snapshot rollback protection, KVM execution and physical durability still require separate evidence. The release media for R31-N remain unchanged.
