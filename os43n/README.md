# R43-N · Replace a mirror while Files stays open

Open **Files** with **F9**, then press **V** to mount. **H** resizes a selected file in the background and **B** copies it. Follow the prompts, choose another file and repeat. With 16 queue pairs on both controllers, the guest can run **15 background operations and one interactive operation**. Start the interactive operation last with **C**, **S** or **Enter**. Use **F10** to search and **F9** to return.

[Measurements](../research/R43-N.md) · [VM verification](verified.log) · [Workers](native43n.py) · [NVMe](devices43n.py) · [PCIe slot](dock43n.py) · [Allocation](runs43n.py) · [Desktop](desktop43n.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

## Try a live replacement

Use only disposable virtual disks. The [lab prerequisites](../os43h/README.md) and environment below apply. Run these commands from the repository root.

```sh
set -eu
lab="$(mktemp -d)/pair"
python3 -B -u os43n/media43n.py prepare "$lab" --sectors 196613
python3 -B -u os43n/media43n.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait
python3 -B -u os43n/media43n.py session "$lab" f9 v bay-eject bay-insert j ret --bay
python3 -B -u os43n/media43n.py session "$lab" f9 v ret --replacement
```

The [persistent lab test](drill.log) follows this sequence. The last two sessions should both show `saved`. The launcher's **bay-eject** requests QEMU removal and sends **D** to Files. The resident verifies the primary, disconnects the mirror and acknowledges the PCIe event. At this point only the primary holds new writes. **bay-insert** creates a new blank `newctl.img` exclusively and attaches its controller. **J** asks the guest to verify and rebuild it. Wait for **Mirror rebuilt / verified**. Retain the lab directory, including its TPM state. Use **--replacement** on future boots to select the new disk. **--bay** selects the original disk. Never delete the original as part of this exercise.

![Files after rebuilding the replacement in the live Q35 session](rebuilt.png)

For a longer exercise, start the second session with only `--bay` after the directory argument. Type `f9 v bay-eject`, edit an existing file and save, then use `bay-insert j`. The [live test](replacement.log) also rejects a wrong serial and a nonblank spare. The bay is a managed secondary slot. Keep the primary attached. Wait for other jobs to finish before removal or rejoin. A failed join leaves the primary as the sole authoritative device. Keep a separate backup.

## Before using an existing volume

**Back up the volume and retain its matching signed deployment.** Sparse files can upgrade the directory to `PZFSL001`. Fragmented writes can upgrade it to `PZFSM001`. If the header cannot hold a file's continuation records, the guest borrows free directory rows and commits `PZFSN001`. The format persists after shrink or deletion. Use the R43-N resident for the new format. Older maintenance tools cannot manage it. There is no downgrade tool.

Files prefers one contiguous allocation. The directory has 36 shared continuation entries and 1,024 rows shared by files and overflow metadata. Each borrowed row holds 13 runs. The current per-file limit is 512 runs. A copy-on-write operation needs free data pages and metadata while its source remains readable. Either resource can run out. Sparse holes read as zeros.

## Reproduce the new cases

Use a full checkout on Linux x86-64 with the [Q35 lab prerequisites](../os43h/README.md), Python 3.11 or newer with assertions, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm in TPM 2.0 mode, virt-firmware, signing tools and local sockets. Start at the repository root. Load `. vm-lab/env` if you installed the tools there. The scripts below create fresh disposable media.

| Command | What to check |
| --- | --- |
| `python3 -B -u os43n/burst43n.py` | 16 pending writes, input, ordered publication and cold reads |
| `python3 -B -u os43n/extents43n.py` | 41 runs, four overflow rows, cold repair and reclamation |
| `python3 -B -u os43n/replacement43n.py` | Live unplug, single-copy commits, spare refusals, rebuild and repair |
| `python3 -B -u os43n/resync43n.py` | Kill QEMU after the first file, boot with a partial mirror and retry |
| `python3 -B -u os43n/wave43n.py` | Eight counters advance while Search handles a key. All eight sizes survive reboot |
| `python3 -B -u os43n/scale43n.py` | Eight pending queue entries, full-pool refusal, drain, reuse and a four-queue legacy mount |
| `python3 -B -u os43n/mixed43n.py` | Controllers with eight and five queue pairs admit five split allocations without collisions |
| `python3 -B -u os43n/fragment43n.py` | Fragmented edit, copy, cold reads, repair and reclamation |
| `python3 -B -u os43n/queues43n.py` | Release a primary read while a mirror write is still waiting |

## Try a write beyond 4 GiB

The launcher creates a private deployment with fresh identities. Keep the lab together and use test data.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43n/media43n.py prepare "$lab"
python3 -B -u os43n/media43n.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait --screen "$parent/files.png"
python3 -B -u os43n/media43n.py session "$lab" f9 v ret --screen "$parent/read.png"
python3 -B -u os43n/media43n.py session "$lab" f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret --screen "$parent/done.png"
python3 -B -u os43n/media43n.py session "$lab" f9 v ret f7 --screen "$parent/tail.png"
```

The first two sessions save and reopen `saved` in a file named `test`. The third changes its length to 4,294,967,303 bytes and saves `A5` at offset 4,294,967,302. The fourth should show `000000000000A5` at offset 4,294,967,296. Each read-only session should print the same TPM root as the preceding write session. See [the four-session test](demo43n.py) and [its output](demo.log).

For interactive input, run `python3 -B -u os43n/media43n.py session "$lab"` and type space-separated QEMU key names. A leading `+` sends a key without waiting for the usual operation result. Use `wait` to drain background work and `app:a` to send A to a client. End input to close. For a new pair of files, grow the quota first with **G**. The example deployment allows up to 51,386 pages.

## Controls

| Keys | Effect |
| --- | --- |
| Up, Down, Enter or row click | Select and open a file |
| B, H | Start a copy or resize and immediately return to the list |
| X in the list | Request cancellation of the first eligible background job in slot order |
| C, S | Copy or resize the selected file with a progress view |
| X in progress | Request cancellation of the displayed read, seek, save, copy or resize |
| N, R, Delete | Create, rename or confirm removal |
| D, J in the managed bay | Acknowledge requested mirror removal or rebuild a replacement |
| G, K, U | Grow quota in 4 KiB pages, verify and repair, or unmount |
| F2, F4, F6, F7 | Hex view, decimal byte seek, first window, last window |
| Page Up, Page Down | Move by 64 bytes. Save or discard a changed draft first |
| Enter, Esc | Confirm or save, discard a draft or leave the list |
| F1, F10, F11, Tab, F9 | Use the launcher, search, notifications, task list or Files |

The [editor controls](../os43j/README.md#controls) still apply. File lengths accept 0 through 18,446,744,073,709,551,615. Seeking selects the 64-byte window containing the given offset. In the final window of a maximum-length file, 63 bytes are valid. The screenshot shows the last byte set to `FE`.

![The last window at unsigned 64-bit maximum length](max.png)

The current arena holds 16 workers. The smaller controller queue grant can reduce this further. The default flat launcher offers 16 queues per controller. Use `--queues 4` to exercise a smaller grant. One slot serves interactive commands. A busy source, an existing or reserved name, or a full background pool can cause a refusal. Let pending work finish before creating, renaming, deleting, changing quota, checking replicas or unmounting. Cancellation takes effect at a safe point. A publication in progress must finish. Remount after a controller error.

## Verify and repeat

```sh
set -eu
(cd os43n && sha256sum -c SHA256SUMS)
python3 -B os43n/verify43n.py
python3 -B os43n/negative43n.py
python3 -B os43n/host43n.py
python3 -B os43n/allocation43n.py
python3 -B os43n/metadata43n.py
python3 -B -u os43n/run43n.py "$(mktemp -d)/fresh"
```

The verifier rebuilds the linked regions and checks the retained observations and screenshots. The negative tests remove or change evidence and require rejection. The host checks exercise unprivileged instructions, including the allocation routines for every worker. The final command runs all suites on disposable images, checks the R43-M archive and writes new logs. New identities, timings and completion order can vary. Use `--record` on the flow, wide, background, parallel, wave or replacement scripts only when deliberately replacing the corresponding reference PNGs.

[volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. The lab issuer builds and signs deployment-specific media. Do not commit private keys, firmware variables or persistent TPM state.
