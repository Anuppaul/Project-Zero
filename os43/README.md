# R43 · Recovery and hardware qualification

[Measured results and open gates](../research/R43.md) · [Architecture](../os31/TARGET-ARCHITECTURE.md) · [Component map](components.json) · [Hashes](SHA256SUMS)

**VM lab only. No physical computer has been qualified.** This directory adds a native inventory application, a replicated boot record, exact recovery and a separately signed rescue profile. All guest instructions are literal x86-64 bytes. Python places bytes, provisions disposable fixtures, emulates storage faults and observes test results. No compiler, assembler or Python runtime runs in the guest build or recovery path.

## Run the recovery lab

Start at the repository root. Use the [R42 environment](../os42/README.md), Linux x86-64, QEMU TCG with QMP, OVMF 4M, swtpm 2.0 support, OpenSSL 3 and Python with assertions enabled, cryptography, Pillow and fontTools. Set `QEMU`, `QEMU_DATA`, `OVMF_CODE`, `OVMF_VARS` and `SWTPM` for the installed tools as needed. The signed tests use the [R31-O fixture](../os31o/secure_vm_check.py), the adjacent `OVMF_CODE_4M.secboot.fd`, `vm-lab/root/usr/bin/sbsign`, `virt-fw-vars` in that directory and its Python packages in `vm-lab/root/usr/lib/python3/dist-packages`. Use an isolated test environment with loopback access. Do not use real drives, production keys or personal data.

```sh
(cd os43 && sha256sum -c SHA256SUMS)
python os43/repro43.py
lab=$(mktemp -d)/zero
python os43/media43.py prepare "$lab"
python os43/media43.py advance "$lab"
```

Only `prepare` provisions the seed. Use `advance` once on a fresh lab for a headless demonstration. It sends Down, F5 and F6, checks three desktop frames, then verifies both installed copies and the TPM. The resident emits the successor and reboots. [Recorded run](media.log).

For interactive use with a QEMU window backend, open the same directory with `python os43/media43.py run "$lab"`. The desktop retains the [R42 launcher](../os42/README.md) and generation labels. Pick a launchable app, use F5 to preview, F7 to discard or F6 to install and reboot. Save work first. F8 uses the installed shortcut. The interactive VM is offline. Keep the entire lab private and together. Both release disks contain a per-lab session key. The work volume, NVMe fixture, firmware variables and TPM state are separate.

## Repeat the tests

Each command creates its own temporary lab. The fault tests intentionally terminate their own QEMU processes or damage disposable image files. Run the commands sequentially. Host contention affects the tests' wall-clock deadlines.

```sh
set -e
python os43/probe_check43.py
python os43/check43.py 2
python os43/check43.py 4
python os43/power43.py
python os43/fault43.py
python os43/replay43.py
python os43/secure43.py
python os43/pin43.py
python os43/spare43.py
python os43/volatile43.py
python os43/barrier43.py
python os43/soak43.py --baseline --seconds 600
python os43/soak43.py --seconds 600
python os43/soak43.py --cpus 1 --seconds 300
```

The elapsed-time workload defaults to 86,400 seconds if the duration is omitted. Allow extra time for setup and final checks. The recorded runs are much shorter. Save the full output and require a successful exit and final PASS line. A stopped run gives no endurance result. The [replay checker](repro43.py) rebuilds the public byte slices, checks screenshots, decodes receipts and recomputes publication chains. Run the VM commands for fresh observations.

- [Resident changes](native43.py) add paired ATA targets and a pre-mount durability check. [banks.bin](banks.bin) and [dbes.bin](dbes.bin) are linked resident slices.
- [EFI recovery](recovery43.py) scans the paired devices, consults the OS TPM index and repairs only an exact committed bank. [developer.bin](developer.bin) and [sealed.bin](sealed.bin) contain a public reference pair identifier. The latter uses a placeholder digest. Neither file is a signed deployment image. Signed tests create temporary matching media, a fresh key and isolated OVMF variables.
- [Volatile media](volatile43.py) exposes one local loopback NBD connection per disposable drive. It keeps writes in RAM until a flush arrives. The [barrier error test](barrier43.py) rejects the flush. There is no network storage dependency in Zero OS.

## Standalone inventory

![UEFI inventory captured in the pc VM](pc.png)

[QUALIFY.EFI](QUALIFY.EFI) is an unsigned, non-installing x86-64 EFI utility. Check it with `python os43/probe43.py` and the manifest. It calls firmware console, graphics and PCI services, checks the Secure Boot variables and looks for TCG2. Its memory test covers 2 MiB of its own image only. It performs no disk writes, TPM enrollment or firmware variable updates. Press Escape to return or wait about 90 seconds.

All display values are hexadecimal. SWEEPS should reach 00000020. Record RAMERR, IOERR, READ and PCI as well as the device counts. HV reports a CPU flag. SB reports the combined firmware check and TCG2 reports protocol availability. Neither a flag nor a device count confirms platform eligibility. [Q35 screen](q35.png) · [Independent device comparison](inventory.log).

On authorized spare hardware, use only the inventory utility through the owner's trusted EFI boot process. Follow the platform's approved signing policy and preserve Secure Boot and the existing TPM. Record a photo of the full screen and the exact firmware and device profile. Stop if no trusted launch path is available. The OS media layout and power interruption harnesses above are confined to the lab. See the [qualification checklist](../research/R43.md#physical-qualification-still-required) before making any support claim.
