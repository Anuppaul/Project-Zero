# R43-M · Concurrent file operations on paired NVMe storage

Open **Files** with **F9** and mount with **V**. Select a file and press **B** to copy it in the background or **H** to resize it. Enter the destination name or byte count. Select a different file and repeat. With eight queue pairs available, Files accepts **seven background jobs and one interactive operation**. Start the interactive operation last with **C**, **S** or **Enter**. Use **F10** to search and **F9** to return.

[Measurements](../research/R43-M.md) · [VM verification](verified.log) · [Workers](native43m.py) · [NVMe](devices43m.py) · [Allocation](runs43m.py) · [Desktop](desktop43m.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

The center shows the interactive resize. The bottom line shows the seven other jobs and their total progress in physical pages. [The recorded run](wave.log) includes separate progress readings and the results after reboot.

![One interactive resize and seven background jobs on the QEMU desktop](eight.png)

## Before using an existing volume

**Back up the volume and retain its matching signed deployment.** The first fragmented write commits directory format `PZFSM001`. A wide file on an older contiguous volume upgrades it to `PZFSL001`. These changes persist after shrinking or deleting files. Use the R43-M resident to read either format. Older maintenance tools cannot manage the upgraded volume. There is no downgrade tool. Use a disposable lab for the examples below.

Files prefers one contiguous extent. If necessary it can combine smaller free ranges. The directory has room for **36 additional extents across the whole volume**. A replacement needs free data pages and metadata while the original is still readable. If either runs out, the job can report no space even when some pages are free. Sparse holes read as zeros. Logical length and allocated bytes can differ substantially.

## Reproduce the new cases

Use a full checkout on Linux x86-64 with the [Q35 lab prerequisites](../os43h/README.md), Python 3.11 or newer with assertions, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm in TPM 2.0 mode, virt-firmware, signing tools and local sockets. Start at the repository root. Load `. vm-lab/env` if you installed the tools there. The scripts below create fresh disposable media.

| Command | What to check |
| --- | --- |
| `python3 -B -u os43m/wave43m.py` | Eight counters advance while Search handles a key. All eight sizes survive reboot |
| `python3 -B -u os43m/scale43m.py` | Eight pending queue entries, full-pool refusal, drain, reuse and a four-queue legacy mount |
| `python3 -B -u os43m/mixed43m.py` | Controllers with eight and five queue pairs admit five split allocations without collisions |
| `python3 -B -u os43m/fragment43m.py` | Fragmented edit, copy, cold reads, repair and reclamation |
| `python3 -B -u os43m/queues43m.py` | Release a primary read while a mirror write is still waiting |

## Try a write beyond 4 GiB

The launcher creates a private deployment with fresh identities. Keep the lab together and use test data.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43m/media43m.py prepare "$lab"
python3 -B -u os43m/media43m.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait --screen "$parent/files.png"
python3 -B -u os43m/media43m.py session "$lab" f9 v ret --screen "$parent/read.png"
python3 -B -u os43m/media43m.py session "$lab" f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret --screen "$parent/done.png"
python3 -B -u os43m/media43m.py session "$lab" f9 v ret f7 --screen "$parent/tail.png"
```

The first two sessions save and reopen `saved` in a file named `test`. The third changes its length to 4,294,967,303 bytes and saves `A5` at offset 4,294,967,302. The fourth should show `000000000000A5` at offset 4,294,967,296. Each read-only session should print the same TPM root as the preceding write session. See [the four-session test](demo43m.py) and [its output](demo.log).

For interactive input, run `python3 -B -u os43m/media43m.py session "$lab"` and type space-separated QEMU key names. A leading `+` sends a key without waiting for the usual operation result. Use `wait` to drain background work and `app:a` to send A to a client. End input to close. For a new pair of files, grow the quota first with **G**. The example deployment allows up to 51,386 pages.

## Controls

| Keys | Effect |
| --- | --- |
| Up, Down, Enter or row click | Select and open a file |
| B, H | Start a copy or resize and immediately return to the list |
| X in the list | Request cancellation of the first eligible background job in slot order |
| C, S | Copy or resize the selected file with a progress view |
| X in progress | Request cancellation of the displayed read, seek, save, copy or resize |
| N, R, Delete | Create, rename or confirm removal |
| G, K, U | Grow quota in 4 KiB pages, verify and repair, or unmount |
| F2, F4, F6, F7 | Hex view, decimal byte seek, first window, last window |
| Page Up, Page Down | Move by 64 bytes. Save or discard a changed draft first |
| Enter, Esc | Confirm or save, discard a draft or leave the list |
| F1, F10, F11, Tab, F9 | Use the launcher, search, notifications, task list or Files |

The [editor controls](../os43j/README.md#controls) still apply. File lengths accept 0 through 18,446,744,073,709,551,615. Seeking selects the 64-byte window containing the given offset. In the final window of a maximum-length file, 63 bytes are valid. The screenshot shows the last byte set to `FE`.

![The last window at unsigned 64-bit maximum length](max.png)

The smaller controller queue allowance sets the worker limit, capped at eight. One slot serves interactive commands. A busy source, an existing or reserved name, or a full background pool can cause a refusal. Let pending work finish before creating, renaming, deleting, changing quota, checking replicas or unmounting. Cancellation takes effect at a safe point. A publication in progress must finish. Remount after a controller error.

## Verify and repeat

```sh
set -eu
(cd os43m && sha256sum -c SHA256SUMS)
python3 -B os43m/verify43m.py
python3 -B os43m/negative43m.py
python3 -B os43m/host43m.py
python3 -B os43m/allocation43m.py
python3 -B -u os43m/run43m.py "$(mktemp -d)/fresh"
```

The verifier rebuilds the linked regions and checks the retained observations and screenshots. The negative tests remove or change evidence and require rejection. The host checks exercise unprivileged instructions, including the allocation routines for every worker. The final command runs all suites on disposable images, checks the R43-L archive and writes new logs. New identities, timings and completion order can vary. Use `--record` on the flow, wide, background, parallel or wave scripts only when deliberately replacing the corresponding reference PNGs.

[volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. The lab issuer builds and signs deployment-specific media. Do not commit private keys, firmware variables or persistent TPM state.
