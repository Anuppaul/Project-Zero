# R43-I · Expand and recover user storage

[Research and test results](../research/R43-I.md) · [Guest code](native43i.py) · [Linked storage region](storage.bin) · [Offsets and digest](components.json) · [Verification](verified.log) · [Checksums](SHA256SUMS)

The signed maintenance service adds a third GPT partition to the recovered R43-H disk. It allocates space for files, keeps a separate mirror, and commits the directory through TPM 2.0. The desktop can exchange user files with this volume through explicit maintenance commands. Ordinary desktop boots retain the original PZFS v1 work disk. They can run without the mirror or maintenance media attached.

## Run a disposable deployment

Use a complete checkout and the [Q35 environment](../os43h/README.md) on Linux x86-64 with Python 3.11 or later, assertions enabled, OVMF 4M Secure Boot, QEMU TCG, swtpm 2.0 mode, virt-firmware, the signing tools and local loopback. Use only a fresh private directory and test data. The emulator, local owner, firmware enrollment and the lab TPM owner are trusted. The fixture includes temporary network test material. Never publish the lab directory or attach real disks.

Load the existing VM environment first if available with `. vm-lab/env`. Run from the repository root.

```sh
set -eu
base="$(mktemp -d)"
lab="$base/disk"
pzfs_owner() {
    python3 -B -u os43i/media43i.py "$1" "$lab" "${@:2}"
}
pzfs_owner prepare --sectors 262144
pzfs_owner format 0
pzfs_owner grow 1 --pages 8192
pzfs_owner put 2 --name report.bin --file os43i/storage.bin
pzfs_owner list 3
pzfs_owner get 3 --name report.bin --file "$base/readback"
cmp os43i/storage.bin "$base/readback"
pzfs_owner rename 3 --name report.bin --to 'নথি'
pzfs_owner scrub 4
pzfs_owner export-home 4 --record 6 --desktop-gen 9 --name agenda
pzfs_owner save-home 5
pzfs_owner boot
```

The example uses Bash. The argument after the action in the shell function is the expected volume generation. Every successful format, grow, put, delete, rename, export-home or save-home advances it by one. List, get, scrub, restore-home, import-home and boot leave it unchanged. A stale request is rejected. After an uncertain commit, list the expected old or next generation to check which one survived. Retry format only with the same deployment and TPM.

* **Prepare** issues the owner profile, runs R43-H on the fresh NVMe image and replaces the private maintenance boot medium with the signed storage service. The signing directory is discarded. Format checks both disks and publishes an initially empty directory with 16 pages.
* **Grow** raises the logical page limit within the existing partition. The example assigns 32 MiB. List reports generation, used pages, assigned pages and the maximum allowed by the partition. Each file line reports first page, page count, exact byte length and name.
* **Put** creates or atomically replaces a file. Get requires an unused host output path. Delete takes `--name` and frees that extent for reuse. Scrub verifies both copies of all live files, repairs bad copies and then repairs missing current directories.
* **Export-home** copies an existing desktop file to the expanded volume. **Import-home** copies an expanded file of at most 192 bytes into an existing desktop user file. Supply the current desktop generation and the target record ID separately. The fresh desktop starts at generation 9 with Documents at ID 4, welcome at 5 and agenda at 6. Import commits a new desktop generation.
* **Save-home** stores the newest valid desktop slot as protected `@home`. It rejects a duplicate or older backup. **Restore-home** uses the latest authenticated backup, refuses to overwrite a newer valid desktop or a conflicting same-generation slot, and performs no writes for identical content. These operations require the original work volume outside the two mutable slots. Home operations end in maintenance mode. Use boot to return to the ordinary desktop.

### If the user partition and both desktop slots are lost

Keep the same TPM, enrolled firmware, signed service, GPT, release, mirror and work disk. Use the last committed volume generation for both commands. For example, after the sequence above run `pzfs_owner restore-home 6` first and then `pzfs_owner scrub 6`. Finish with `pzfs_owner boot`. Restore-home can read the saved slot from the mirror and finishes in firmware. Scrub hands control back to the ordinary desktop, which needs a working PZFS v1 volume. Scrub alone cannot restore that separate device. Do not format a damaged deployment.

The owner tool sends one request per firmware boot. Python handles media layout, signing fixtures, VM control, data transport and observation. File selection, allocation, disk writes, crash ordering, hashing, TPM publication, desktop transactions and repairs execute as literal x86-64 instructions inside the VM. The linked binary is a relocatable region of the signed application for the 196,613-sector profile. It needs its surrounding selector and deployment constants.

## Reproduce the checks

```sh
set -eu
(cd os43i && sha256sum -c SHA256SUMS)
python3 -B os43i/verify43i.py
python3 -B os43i/negative43i.py
python3 -B os43i/host43i.py
python3 -B -u os43i/run43i.py "$(mktemp -d)/fresh"
```

The first two Python checks re-link the service and check the retained observations. The host check executes the allocator from an anonymous mapping changed from writable to executable. The final command launches new VMs, including [interrupted writes](power43i.py), [complete partition loss](loss43i.py) and [independent processes](drill43i.py). It requires the same environment and writes fresh logs outside the checkout. The [previous milestone checks](prior.log) revalidate archived R43-H results and exercise its GPT builder separately.
