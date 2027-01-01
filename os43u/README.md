# R43-Q through R43-U · Expand a running volume and replace a member

[Engineering results](../research/R43-U.md) · [VM receipts](verified.log) · [Rejection checks](negative.log) · [Worker and volume code](native43u.py) · [Controllers](devices43u.py) · [PCIe bays](dock43u.py) · [File manager](desktop43u.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

Use a fresh disposable deployment. This is a Q35 research profile. Retain the boot and mirror disks, all expansion images, firmware variables, matching TPM state and a separate backup. Keep the directory private. The launcher refuses an existing deployment name at creation. It accepts only its R43-U manifest.

## Try both mirrored ranges

From the repository root, load the [lab prerequisites](../os43h/README.md). Use Linux x86-64, Python with assertions, Pillow, QEMU with TCG, OVMF 4M Secure Boot, swtpm 2.0, virt-firmware and the local signing tools used by the fixture. The launcher supplies hardware events and keyboard input. The guest handles provisioning, file operations, TPM publication and repairs.

```sh
set -eu
lab="$(mktemp -d)/disk"
python3 -B -u os43u/media43u.py prepare "$lab" --sectors 131072
python3 -B -u os43u/media43u.py session "$lab" f9 v add:8 e add:8 e n a ret s 9 1 4 2 2 7 2 ret n b ret ret h i ret --expansion
python3 -B -u os43u/media43u.py session "$lab" f9 v swap:1 swap:2 down ret --expansion
python3 -B -u os43u/media43u.py session "$lab" f9 v down ret esc k --expansion
```

This is the [recorded operator test](swap.log). F9 opens Files. V mounts the user volume with automatic recovery enabled. Each `add:8` inserts two NVMe endpoints. **E** enrolls them together after the guest verifies both identities, sizes and all payload pages. Each pair adds eight usable 4 KiB pages. File `a` occupies 2,232 pages. Copy-on-write places `hi` from file `b` on the first expansion pair. The next session replaces both copies separately. The last session reads the text from the new media and runs **K** to check the copies.

Use `swap:1` through `swap:4` at the mounted file list. Each requests a managed PCIe removal, waits for guest retirement, creates a fresh blank image and inserts it on the same port. The guest schedules the rebuild without a retry key. The lab preserves the old image and opens the new `.spare.img` on subsequent boots. Each port supports one such saved swap in this launcher. Use a new deployment to repeat the full exercise. The [failure test](tier43u.py) tries multiple physical candidates on one port.

A removed expansion member leaves the directory and verified reads available. Writes return a read-only error. A mounted guest with a rejected candidate remains degraded. A missing member on cold mount is supported when the other three members of the two added pairs are present and valid. A stale recovery label, wrong role or second missing member blocks the mount. Hardware insertion during a running session uses the managed Q35 ports. Retain the original boot drive to start the VM.

## Worker capacity

The flat two-controller launcher requests 96 queue pairs by default. Use `--queues 8` for a smaller grant. **B** starts a background copy and **H** a background resize. **X** cancels an eligible operation. The interactive slot stays separate. **T** toggles automatic quota changes during the current mount. **G** sets a fixed quota within the physical ceiling.

The expansion fixture normally starts with 40 primary and 64 secondary queue pairs. The additional controllers must cover the secondary grant. The flat 96-worker measurement and six-controller recovery measurement use different hardware configurations. The [memory layout](layout43u.py) reserves the full private space even at smaller grants.

## Reproduce and verify

```sh
(cd os43u && sha256sum -c SHA256SUMS)
python3 -B os43u/verify43u.py
python3 -B os43u/negative43u.py
python3 -B -u os43u/run43u.py "$(mktemp -d)/fresh"
```

The first three commands check the saved files and receipts. The last command launches new guest tests, including deliberate power cuts, and checks their observations. It writes to a new directory. Run individual cases directly from the repository root for shorter investigations.

| Test | Observation |
| --- | --- |
| [fleet43u.py](fleet43u.py) | 96 pending commands, distinct DMA buffers, live Search, directory publication order, cold reads |
| [tier43u.py](tier43u.py) | Six disks, replacement rejections, actual partial copy at a power cut, automatic recovery, new write and cold scrub |
| [fence43u.py](fence43u.py) | Two missing members in one or both pairs, incorrect role and stale work label |
| [swap43u.py](swap43u.py) | Operator commands above, preserved retired images and cold checks |
| [growth43u.py](growth43u.py) | Earlier one-pair format, cold degraded read, denied write, corruption and repair |
| [enroll43u.py](enroll43u.py) | Cut immediately before the new capacity reaches the TPM |
| [upgrade43u.py](upgrade43u.py) | Interrupt the second pair before TPM publication, remount the first range and retry |
| [combined43u.py](combined43u.py) | Primary failover, write to an expansion disk and automatic primary rebuild |
| [timeout43u.py](timeout43u.py) | Withheld completion and controller quarantine |

The signed deployment is specific to the lab. [volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. They cannot boot by themselves. The issuer creates fresh deployment-specific boot images. Keep the generated lab, signing material and TPM files out of version control.
