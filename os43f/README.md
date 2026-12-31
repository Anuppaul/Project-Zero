# R43-F · Signed recovery of the partition tables

[Study and limits](../research/R43-F.md) · [Native instructions](native43f.py) · [Code bytes](gpt.bin) · [Symbols and ranges](components.json) · [Checksums](SHA256SUMS)

This is a recovery medium for the dedicated 64 MiB Q35 deployment. Its signed application can reconstruct the original partition metadata, restore the primary EFI file and recover a TPM-bound bank. The normal selector, archive and TPM publication rules are unchanged. See the [before](before.log) and [after](after.log) runs for a firmware repair that could disappear when power was cut.

## Private, repeatable drill

Start at the repository root with a full checkout and the [R43-E environment](../os43e/README.md). Use Linux x86-64, Python 3.11 or later with assertions, QEMU system x86 with TCG, OVMF 4M and its Secure Boot variant, swtpm 2.0 support, loopback access, sufficient temporary storage and the project signing tools. Set [the VM paths](../os43d/README.md) or source the project lab environment when installed. The lab uses disposable signing credentials. Keep the entire lab private because the OS image contains a per-lab session key.

```sh
set -e
lab=$(mktemp -d)/sealed
python3 -B -u os43f/media43f.py prepare "$lab"
python3 -B -u os43f/media43f.py drill "$lab"
```

The [drill](media43f.py) reopens the prepared lab in a separate process. All damage and VM activity occur on a temporary copy. It first changes the GPT signature, header checksum and partition names with the protective MBR erased. Next it erases both partition tables, the EFI partition and the active bank together. A final cold start removes the archive and the spare and launches Goals. The tool compares the entire primary, the archive, the spare, release and catalog NV values and the source inventory. The manifest detects accidental edits. Use only private fixtures that you generated yourself.

## Reproduce the tests

The first block verifies the committed data, independently rebuilds the native extension and checks altered copies of the observations. The optional host test also needs permission to change a private anonymous page from writable to executable. It exercises the same two pure guest routines with a small x86-64 calling convention adapter.

```sh
set -e
(cd os43f && sha256sum -c SHA256SUMS)
python3 -B os43f/verify43f.py
python3 -B os43f/negative43f.py
python3 -B os43f/host43f.py
python3 -B os43e/verify43e.py
python3 -B os43e/negative43e.py
```

Use a fresh directory for live logs. The baseline and barrier tests intentionally reproduce the earlier failure. The tests assert the observed OVMF behavior of this profile. A firmware version with a different automatic repair policy can change those observations.

```sh
set -e
out=$(mktemp -d)
python3 -B -u os43f/baseline43f.py >"$out/base.log" 2>&1
python3 -B -u os43f/barrier43f.py --prior >"$out/before.log" 2>&1
python3 -B -u os43f/barrier43f.py >"$out/after.log" 2>&1
python3 -B -u os43f/check43f.py >"$out/check.log" 2>&1
python3 -B -u os43f/power43f.py >"$out/power.log" 2>&1
python3 -B -u os43f/denial43f.py >"$out/deny.log" 2>&1
python3 -B -u os43f/binding43f.py >"$out/binding.log" 2>&1
python3 -B -u os43f/replay43f.py >"$out/drill.log" 2>&1
python3 -B os43f/verify43f.py "$out"
```

[Original behavior](base.log) · [Functional tests](check.log) · [Abrupt exits](power.log) · [Refusals](deny.log) · [TPM and ordinary boot](binding.log) · [Saved lab](drill.log) · [Host checks](host.log) · [Earlier evidence checks](previous.log)

Only `gpt.bin` is the extracted recovery code. Its entry points depend on the signed PE image, selected device and read-only deployment template. Generate the complete private test media with `prepare`. The tool has no physical disk mode.
