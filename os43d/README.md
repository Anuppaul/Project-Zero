# R43-D · Native ATA retry and VM endurance

[Measured results](../research/R43-D.md) · [24-hour instructions and open requirements](QUALIFICATION.md) · [Native bytes](native43d.py) · [Release page](banks.bin) · [Catalog driver](work43d.py) · [PC work volume bytes](work.bin) · [Q35 work volume bytes](q35-work.bin) · [Symbols](components.json) · [Checksums](SHA256SUMS)

The PC catalog installer and resident share the same timed secondary ATA driver. A fresh PC desktop checks shared ATA channel status before retrying a timed-out operation. The first diagnostic survives a refused retry. The two role claims, inactive bank constraint, verification and TPM publication order remain in force. The Q35 signed rescue profile uses its ICH9 timer on the work disk and keeps the release pair on virtio. Previously installed media retain the resident they booted with.

## Host setup

Use a complete repository checkout on Linux x86-64 with procfs, Python 3.11 or newer with assertions enabled, cryptography, Pillow, fontTools, OpenSSL 3, OVMF 4M, swtpm with TPM 2.0 and QEMU system x86 with QMP, PC, Q35, user networking, USB, NVMe and VMware SVGA support. Use local loopback and private disposable images. No hardware TPM, raw drive or production key is needed. Python handles host-side byte layout, fixtures, observations and verification. All changed guest instructions are literal x86-64 bytes.

Run from the repository root. The [day supervisor](qualify43d.py) searches PATH for QEMU and swtpm and uses the firmware paths below by default. For the individual lab commands export equivalent installed paths. If you already have the project-local lab tools configured, source `vm-lab/env` instead. The [signed tests](../os43/README.md) additionally need the R31-O signing fixtures, sbsign, virt-fw-vars and the matching Secure Boot firmware. They are separate from the endurance worker.

```sh
export QEMU="$(command -v qemu-system-x86_64)"
export SWTPM="$(command -v swtpm)"
export QEMU_DATA=/usr/share/qemu
export OVMF_CODE=/usr/share/OVMF/OVMF_CODE_4M.fd
export OVMF_VARS=/usr/share/OVMF/OVMF_VARS_4M.fd
```

## Start an independent endurance run

The default requires working KVM, two vCPUs and 86,400 uninterrupted seconds. Use a new result directory and follow the [unattended instructions](QUALIFICATION.md) if disconnecting from the host.

```sh
set -e
out="$HOME/zero-day-$(date +%Y%m%d-%H%M%S)"
python3 -B -u os43d/qualify43d.py "$out"
python3 -B os43d/check_report43d.py "$out"
```

A short TCG rehearsal exercises the same observer and final checks. Specify the duration and accelerator on both commands.

```sh
set -e
out=$(mktemp -d)/rehearsal
python3 -B -u os43d/qualify43d.py "$out" --accel tcg --seconds 180
python3 -B os43d/check_report43d.py "$out" --accel tcg --minimum 180
```

[Example report](report.md) · [JSON](report.json) · [VM log](short.log) · [Journal](short.journal) · [Blocked KVM result](blocked.json)

## Try the desktop and repeat the storage tests

```sh
set -e
python3 -B os43d/probe43d.py --accel tcg
lab=$(mktemp -d)/desktop
python3 -B os43d/media43d.py prepare "$lab"
python3 -B os43d/media43d.py advance "$lab"
```

The offline demo previews, installs and boots a successor, compares the two copies and reads the committed anchor. With a display backend, `python3 -B os43d/media43d.py run "$lab"` opens the [interactive desktop](../os42/README.md). Keep the entire lab private. The disks contain a per-lab session key.

Run cases sequentially to avoid contending for guest timeouts. They provision fresh fixtures and intentionally cut power to their own QEMU instances. The old and new delayed-flush reproducers hold each drive busy through the install timeout, try a preview, allow the late flush to complete and cut power. The final cold install must advance the release index once.

```sh
set -e
python3 -B -u os43d/catalog43d.py
python3 -B -u os43d/catalog43d.py --sector
python3 -B -u os43d/late43d.py --legacy
python3 -B -u os43d/late43d.py
for test in retry clock barrier power inflight cache errors replay
do
    python3 -B -u os43d/run43d.py "$test" --accel tcg
done
for count in 2 4
do
    python3 -B -u os43d/run43d.py generations --cpus "$count" --accel tcg
done
python3 -B -u os43d/interrupt43d.py
python3 -B -u os43d/run43d.py secure-cache --accel tcg
python3 -B -u os43d/run43d.py signed --accel tcg
```

To repeat on a KVM host, run the probe and each `run43d.py` case with `--accel kvm`. Use the `primary` and `archive` cases for the two delayed flushes. The standalone before/after comparison, cancellation control and media demo use TCG.

## Verify the published evidence offline

```sh
set -e
(cd os43d && sha256sum -c SHA256SUMS)
python3 -B os43d/verify43d.py
python3 -B os43d/journal43d.py os43d/short.journal --minimum 180 --accel tcg
```

The verifier rebuilds the public driver page, checks each recorded relocation and branch target, replays the R43-C recovery oracle against these new VM logs and exercises negative controls. The stand-alone journal and report readers need only the Python standard library. A successful offline check confirms the supplied evidence. Run fresh VMs for host-specific results.
