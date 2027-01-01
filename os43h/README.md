# R43-H · Replace the OS disk with a larger NVMe namespace

[Measurements and scope](../research/R43-H.md) · [Native implementation](native43h.py) · [Recovery bytes](replace.bin) · [Normal scan bytes](scan.bin) · [Write sites](components.json) · [Checksums](SHA256SUMS)

A 64 MiB archive can restore the signed OS onto a different-sized blank target. Each grant identifies one exact namespace and sector count. The recovery guest reads the capacity, checks the whole device, builds both GPT headers and verifies the restored disk. The EFI and release partitions retain their original sizes. Additional space stays unallocated.

## Reproduce a replacement

Use a full checkout on Linux x86-64 with the [signed Q35 tools](../os43e/README.md), [VM environment](../os43d/README.md), Python 3.11 or newer with assertions enabled, QEMU TCG, OVMF 4M Secure Boot, virt-firmware, swtpm with TPM 2.0, loopback TCP and private storage. The R43-G firmware selection and signed test setup are reused. Run from the root with the VM paths exported. If the project-local environment is already installed, load it with `. vm-lab/env`.

```sh
set -e
lab="$(mktemp -d)/replacement"
python3 -B -u os43h/media43h.py prepare "$lab" --sectors 2097152
python3 -B -u os43h/media43h.py recover "$lab"
python3 -B -u os43h/media43h.py recover "$lab"
python3 -B -u os43h/media43h.py boot "$lab"
```

The example selects a 1 GiB disk. Multiply the desired number of MiB by 2,048 to obtain the 512-byte sector count. The minimum is 131,072 sectors. The largest complete run here used 16,777,217 sectors. Full-device checks take longer as capacity grows. The recovery observer waits up to 180 seconds for the resident receipt by default. To change the wait, pass `--timeout SECONDS` to `recover`.

* **Prepare** creates a new private test directory, enrolls the firmware and software TPM, signs the images and creates the empty target. It discards the signing directory. The manifest detects accidental changes to the lab.
* **Recover** selects the signed maintenance drive for one firmware boot. The guest alone writes the target and advances the TPM grant. Run the command again after an interruption with the same media and TPM state. Repeating a completed replacement should write zero bytes.
* **Boot** starts the ordinary signed selector without either recovery drive. It checks the desktop, protection of private pages and launch of Goals. The separate catalog and package devices remain attached.

Keep the directory private. The test OS includes a session key. Only use disposable fixtures created by the tool. Never supply production keys, physical disks or untrusted VM files. If an already issued grant has the wrong size, the guest must refuse the replacement.

## Verify and rerun

```sh
set -e
(cd os43h && sha256sum -c SHA256SUMS)
python3 -B os43h/verify43h.py
python3 -B os43h/negative43h.py
python3 -B os43h/host43h.py
python3 -B os43g/verify43g.py
python3 -B os43g/negative43g.py
```

The [host test](host43h.py) requires permission to change private anonymous memory from writable to executable. It calls the linked x86-64 GPT builder directly with a small machine-code adapter. The two committed binary regions contain relocatable instruction evidence. The issuer links the surrounding EFI application and signs a fresh deployment.

For new QEMU observations choose a new output directory. The [runner](run43h.py) writes separate logs, checks each completed suite and checks the full set at the end. The `deny` suite uses a sparse file larger than 2 TiB to test rejection of an incorrect high-order size. Use a temporary filesystem with sparse-file support. All disks belong to disposable VMs.

```sh
out="$(mktemp -d)"
python3 -B -u os43h/run43h.py "$out/short" --suite plusone
python3 -B -u os43h/run43h.py "$out/full"
```

[Functional tests](lab43h.py) · [Interrupted writes](power43h.py) · [Storage faults](storage43h.py) · [Authorization](denial43h.py) · [Ordinary boot](binding43h.py) · [Persistent drill](drill43h.py) · [Independent verifier](verify43h.py)
