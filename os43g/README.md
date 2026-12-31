# R43-G · Recover Zero OS onto a blank NVMe disk

[Evidence and limits](../research/R43-G.md) · [Native code](native43g.py) · [Instruction bytes](replace.bin) · [Write sites and symbols](components.json) · [Checksums](SHA256SUMS)

This procedure provisions one private Q35 test installation. The guest can reconstruct the entire 64 MiB OS disk without reading the old primary. The signed recovery image, paired read-only archive, original catalog, enrolled firmware and original TPM state must survive. The deployment uses 512-byte sectors, a fixed partition layout, generation zero and a single supported NVMe namespace. Recovery never copies personal files from a lost work volume.

## Run the persistent lab

Use a complete checkout on Linux x86-64 with the [signed lab tools](../os43e/README.md) and [QEMU paths](../os43d/README.md). The tested host uses Python 3.12 with assertions enabled, QEMU system x86 TCG, OVMF 4M Secure Boot, swtpm with TPM 2.0 and private local storage. The EFI signing tools and virt-firmware Python modules must be available in the project lab environment. The storage fault tests also need loopback TCP.

Run these commands from the repository root. Use only disposable directories created by this command. The images include a private test session key and emulator state. Keep the directory private. Never point this tool at physical storage, a production trust store or untrusted images.

```sh
set -e
lab="$(mktemp -d)/replacement"
python3 -B -u os43g/media43g.py prepare "$lab"
python3 -B -u os43g/media43g.py recover "$lab"
python3 -B -u os43g/media43g.py recover "$lab"
python3 -B -u os43g/media43g.py boot "$lab"
```

* **Prepare** creates a new directory and a zero-filled replacement. The disposable issuer signs the resident, ordinary selector and maintenance selector, enrolls the lab and issues one TPM grant. The signing directory is removed. The old primary stays outside the persistent lab.
* **Recover** preserves changes to this lab. It selects the signed maintenance drive for one firmware boot, attaches the archive read-only and lets the guest decide whether to start, resume or refuse. A comparison image exists in observer memory only. The second successful invocation should write zero bytes.
* **Boot** disconnects both recovery disks and checks the regular OS, desktop, page permissions, refusal of unsupported update actions and launch of Goals. The catalog and package devices remain present.

Keep the same directory, firmware variables, TPM and disks after an interruption. Retry `recover` when QEMU and swtpm have exited. The manifest checks accidental edits to fixed inputs. It provides no independent trust. The guest checks the signed configuration, release digest, catalog digest and TPM grant. A consumed grant cannot provision a second blank disk. An unrecognizable partial record stops recovery and needs separate authorized service.

## Reproduce the evidence

```sh
set -e
(cd os43g && sha256sum -c SHA256SUMS)
python3 -B os43g/verify43g.py
python3 -B os43g/negative43g.py
python3 -B os43g/host43g.py
python3 -B os43f/verify43f.py
python3 -B os43f/negative43f.py
```

The host comparison test needs permission to switch private anonymous pages from writable to executable. It uses verified guest instructions and a small literal x86-64 adapter. The binary here is the reproducible recovery code region. Each deployment links it with the existing selector, signed constants and fresh authority data before PE signing.

For new VM observations run the following separately from the committed evidence. The verifier checks one complete set of logs. Exact write counts and device splits reflect the tested QEMU configuration.

```sh
set -e
out="$(mktemp -d)"
for task in main:lab durable:durable power:power deny:denial fault:fault drill:drill authority:authority boundary:boundary
do
    python3 -B -u "os43g/${task#*:}43g.py" > "$out/${task%:*}.log" 2>&1
done
PYTHONPATH=os43g python3 -B -c 'from pathlib import Path; import sys,verify43g; verify43g.verify(Path(sys.argv[1]))' "$out"
```

[Lab launcher](lab43g.py) · [Persistent fixture](media43g.py) · [One-time firmware selection](boot43g.py) · [Device errors](fault43g.py) · [Power cuts](power43g.py) · [TPM transitions](boundary43g.py) · [Trust controls](authority43g.py) · [Refusals](denial43g.py) · [Backend observation](durable43g.py) · [Cross-process drill](drill43g.py)
