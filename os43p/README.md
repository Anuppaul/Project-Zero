# R43-P · Add storage and restore redundancy in Files

Open **Files** with **F9**, then press **V** to mount. **H** resizes a selected file in the background and **B** copies it. Follow the prompts, choose another file and repeat. With 64 queue pairs on both controllers, the guest can run **63 background operations and one interactive operation**. Start the interactive operation last with **C**, **S** or **Enter**. Use **F10** to search and **F9** to return.

[Measurements](../research/R43-P.md) · [VM verification](verified.log) · [Workers](native43p.py) · [NVMe](devices43p.py) · [PCIe slot](dock43p.py) · [Capacity](elastic43p.py) · [Allocation](runs43p.py) · [Desktop](desktop43p.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

## Add disk space without rebooting

Use a fresh disposable deployment. Run these commands from the repository root after loading the [lab tools](../os43h/README.md).

```sh
set -eu
lab="$(mktemp -d)/disk"
python3 -B -u os43p/media43p.py prepare "$lab" --sectors 131072
python3 -B -u os43p/media43p.py session "$lab" f9 v add:32 e n t ret ret o k ret k --expansion
python3 -B -u os43p/media43p.py session "$lab" f9 v ret --expansion
```

The [launcher test](volume.log) attaches two blank NVMe devices to independent Q35 root ports. The number in **add:32** is the usable page count on each disk. Mirroring gives 32 extra 4 KiB pages. Each device also needs a 4 KiB identity page. **E** asks the guest to check and enroll both disks. Wait for **Paired disks added**. The file list should now report 2,265 available pages before the new file is created. The next session reads `ok` from `t`.

Run [the combined exercise](combined43p.py) to use the added pages while the primary is offline. The [session log](combined.log) includes the two expansion disk hashes before and after reboot.

For the [boundary test](growth.log) Files actually places `vault` on both new disks and recovers it after one copy is damaged.

![Expanded file list in the running guest](expanded.png)

One extra pair is supported. Keep both disks, the signed boot deployment, the original replica and the matching TPM state together. Continue using **--expansion** on later boots. Once the directory commits the expanded geometry, missing or mismatched expansion media prevent a mount. There is no detach or downgrade operation. After a power cut before publication, mount the original volume with both candidate disks attached and press **E** again. The guest only accepts blank payloads with empty or matching claim pages. Read [the interrupted run](enroll.log) before experimenting.

## Try primary failover

Run from the repository root with the lab tools below. Use disposable media. The deployment must start with the authorized primary boot disk. Select **--primary-bay** for a managed primary and a separate fixed mirror. The two managed slot profiles are mutually exclusive.

```sh
set -eu
lab="$(mktemp -d)/disk"
python3 -B -u os43p/media43p.py prepare "$lab" --sectors 131072
python3 -B -u os43p/media43p.py session "$lab" f9 v n t e s t ret ret s a v e d ret primary-unplug ret x ret k primary-return synced k --primary-bay
python3 -B -u os43p/media43p.py session "$lab" f9 v ret --primary-bay
```

The [recorded run](owner.log) creates `test` with the text `saved`. **primary-unplug** requests PCIe removal through QEMU. The guest sees the event without a keypress, fences the primary and keeps the file available on the mirror. After the edit, **K** checks that sole copy. Now there is no redundancy. Protect the surviving disk and its matching TPM state.

![Files reporting the primary offline and the mirror active](promoted.png)

**primary-return** inserts the original medium. Files detects its presence and schedules the rebuild when the workers drain. The launcher token **synced** waits for completion without sending a key. The guest verifies the source, deployment, disk layout and TPM root before restoring live data and then the current directory. **K** checks both copies. Reopening the file in the next session should show `savedx`. An unsuitable primary stays excluded. **D** can acknowledge ejection of a rejected device in the degraded primary bay. A fresh blank disk cannot replace the signed boot medium in this procedure.

![Files after successful rejoin with automatic capacity enabled](restored.png)

## Scale the volume

Press **T** in the file list to enable automatic quota changes for this mount. Save, resize, copy or delete a file. The next successful publication adjusts the quota in 4 KiB pages to cover the highest occupied physical page. The lower bound is 16 pages. The upper bound is the base geometry plus any committed expansion. The allocator rounds up to a power of two where space permits. Sparse holes do not allocate pages. Shrinking or deleting the highest runs can return quota. Quota adjustment leaves physical capacity unchanged. Use **E** to add physical space.

**T** again retains the present quota as a fixed limit. A successful manual grow with **G** also selects fixed mode. On remount the committed quota survives and automatic adjustment starts off. Keep space for an independent copy during a write. A full volume can refuse an edit even if its final length would fit.

## Try secondary replacement

Use only disposable virtual disks. The [lab prerequisites](../os43h/README.md) and environment below apply. Run these commands from the repository root.

```sh
set -eu
lab="$(mktemp -d)/pair"
python3 -B -u os43p/media43p.py prepare "$lab" --sectors 196613
python3 -B -u os43p/media43p.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait
python3 -B -u os43p/media43p.py session "$lab" f9 m bay-eject bay-insert j ret --bay
python3 -B -u os43p/media43p.py session "$lab" f9 v ret --replacement
```

This sequence uses **M** to select manual rejoin for this mount. In the default **V** mode use `bay-insert synced` for automatic rebuild. The [persistent lab test](drill.log) follows this sequence. The last two sessions should both show `saved`. The launcher's **bay-eject** requests QEMU removal and sends **D** to Files. The resident verifies the primary, disconnects the mirror and acknowledges the PCIe event. At this point only the primary holds new writes. **bay-insert** creates a new blank `newctl.img` exclusively and attaches its controller. **J** asks the guest to verify and rebuild it. Wait for **Mirror rebuilt / verified**. Retain the lab directory, including its TPM state. Use **--replacement** on future boots to select the new disk. **--bay** selects the original disk. Never delete the original as part of this exercise.

![Files after rebuilding the replacement in the live Q35 session](rebuilt.png)

For a longer exercise, start the second session with only `--bay` after the directory argument. Type `f9 m bay-eject`, edit an existing file and save, then use `bay-insert j`. The [live test](replacement.log) also rejects a wrong serial and a nonblank spare. The bay is a managed secondary slot. Keep the primary attached. Wait for jobs to finish before removal. Automatic rejoin waits for idle workers. For a rejected disk, request removal and use **D** before inserting a different candidate. **J** permits a manual retry. A failed join leaves the primary as the sole authoritative device. Keep a separate backup.

## Before using an existing volume

**Back up the volume and retain its matching signed deployment.** Sparse files can upgrade the directory to `PZFSL001`. Fragmented writes can upgrade it to `PZFSM001`. If the header cannot hold a file's continuation records, the guest borrows free directory rows and commits `PZFSN001`. The format persists after shrink or deletion. An expansion commits `PZFSP001`. Keep an R43-P resident and matching media for that format. Older maintenance tools cannot manage it. There is no downgrade tool.

Files prefers one contiguous allocation. The directory has 36 shared continuation entries and 1,024 rows shared by files and overflow metadata. Each borrowed row holds 13 runs. The current per-file limit is 512 runs. A copy-on-write operation needs free data pages and metadata while its source remains readable. Either resource can run out. Sparse holes read as zeros.

## Reproduce the new cases

Use a full checkout on Linux x86-64 with the [Q35 lab prerequisites](../os43h/README.md), Python 3.11 or newer with assertions, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm in TPM 2.0 mode, virt-firmware, signing tools and local sockets. Start at the repository root. Load `. vm-lab/env` if you installed the tools there. The scripts below create fresh disposable media.

| Command | What to check |
| --- | --- |
| `python3 -B -u os43p/sixtyfour43p.py` | 63 background writes plus an interactive write, input, independent DMA, selection and 64 cold reads |
| `python3 -B -u os43p/restart43p.py` | Interrupt unattended primary rebuild, retry on mount and boot again |
| `python3 -B -u os43p/spare43p.py` | Reject two bad candidates, rebuild a valid spare automatically and read after reboot |
| `python3 -B -u os43p/growth43p.py` | Cross the physical boundary and repair data on the second pair |
| `python3 -B -u os43p/enroll43p.py` | Lose power just before publishing the larger volume, retry and reject a duplicate |
| `python3 -B -u os43p/guard43p.py` | Reject a foreign serial, unequal disks and occupied media |
| `python3 -B -u os43p/combined43p.py` | Add capacity, save on new pages while the primary is absent, repair and cold read |
| `python3 -B -u os43p/volume43p.py` | Add disks in Files, save a file and read it in another process |
| `python3 -B -u os43p/pool43p.py` | 32 pending NVMe writes, responsive Search, drain and 32 cold reads |
| `python3 -B -u os43p/failover43p.py` | Removal, automatic promotion, degraded remount, blank refusal, live return and quota changes |
| `python3 -B -u os43p/active43p.py` | Primary loss during an 8 MiB resize with a second editor open |
| `python3 -B -u os43p/readfault43p.py` | Device read error, transparent retry and unchanged disk state |
| `python3 -B -u os43p/failure43p.py` | Failed primary flush, surviving save and cold recovery of a stale primary |
| `python3 -B -u os43p/resume43p.py` | Power cut between the first restored file and directory publication |
| `python3 -B -u os43p/capacity43p.py` | Physical ceiling, atomic refusal, shrink, sparse tail and cold reopen |
| `python3 -B -u os43p/owner43p.py` | Launcher sequence above across fresh processes |
| `python3 -B -u os43p/burst43p.py` | 16 pending writes, input, ordered publication and cold reads |
| `python3 -B -u os43p/extents43p.py` | 41 runs, four overflow rows, cold repair and reclamation |
| `python3 -B -u os43p/replacement43p.py` | Live unplug, single-copy commits, spare refusals, rebuild and repair |
| `python3 -B -u os43p/resync43p.py` | Kill QEMU after the first file, boot with a partial mirror and retry |
| `python3 -B -u os43p/wave43p.py` | Eight counters advance while Search handles a key. All eight sizes survive reboot |
| `python3 -B -u os43p/scale43p.py` | Eight pending queue entries, full-pool refusal, drain, reuse and a four-queue legacy mount |
| `python3 -B -u os43p/mixed43p.py` | Controllers with eight and five queue pairs admit five split allocations without collisions |
| `python3 -B -u os43p/fragment43p.py` | Fragmented edit, copy, cold reads, repair and reclamation |
| `python3 -B -u os43p/queues43p.py` | Release a primary read while a mirror write is still waiting |

## Try a write beyond 4 GiB

The launcher creates a private deployment with fresh identities. Keep the lab together and use test data.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43p/media43p.py prepare "$lab"
python3 -B -u os43p/media43p.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait --screen "$parent/files.png"
python3 -B -u os43p/media43p.py session "$lab" f9 v ret --screen "$parent/read.png"
python3 -B -u os43p/media43p.py session "$lab" f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret --screen "$parent/done.png"
python3 -B -u os43p/media43p.py session "$lab" f9 v ret f7 --screen "$parent/tail.png"
```

The first two sessions save and reopen `saved` in a file named `test`. The third changes its length to 4,294,967,303 bytes and saves `A5` at offset 4,294,967,302. The fourth should show `000000000000A5` at offset 4,294,967,296. Each read-only session should print the same TPM root as the preceding write session. See [the four-session test](demo43p.py) and [its output](demo.log).

For interactive input, run `python3 -B -u os43p/media43p.py session "$lab"` and type space-separated QEMU key names. A leading `+` sends a key without waiting for the usual operation result. Use `wait` to drain background work and `app:a` to send A to a client. End input to close. For a new pair of files, grow the quota first with **G**. The default deployment has 51,386 base data pages.

## Controls

| Keys | Effect |
| --- | --- |
| Up, Down, Enter or row click | Select and open a file |
| B, H | Start a copy or resize and immediately return to the list |
| X in the list | Request cancellation of the first eligible background job in slot order |
| C, S | Copy or resize the selected file with a progress view |
| X in progress | Request cancellation of the displayed read, seek, save, copy or resize |
| N, R, Delete | Create, rename or confirm removal |
| V, M | Mount with automatic rejoin or manual rejoin |
| E | Enroll a new pair of NVMe drives in the expansion profile |
| T | Toggle automatic quota adjustment for this mount |
| D, J in the secondary bay | Acknowledge requested mirror removal or rebuild a replacement |
| J in the primary bay | Restore a returned authorized primary from the current mirror |
| G, K, U | Grow quota in 4 KiB pages, verify and repair, or unmount |
| F2, F4, F6, F7 | Hex view, decimal byte seek, first window, last window |
| Page Up, Page Down | Move by 64 bytes. Save or discard a changed draft first |
| Enter, Esc | Confirm or save, discard a draft or leave the list |
| F1, F10, F11, Tab, F9 | Use the launcher, search, notifications, task list or Files |

The [editor controls](../os43j/README.md#controls) still apply. File lengths accept 0 through 18,446,744,073,709,551,615. Seeking selects the 64-byte window containing the given offset. In the final window of a maximum-length file, 63 bytes are valid. The screenshot shows the last byte set to `FE`.

![The last window at unsigned 64-bit maximum length](max.png)

The current supervisor arena and ready bitmap hold 64 workers. The smaller controller queue grant can reduce this further. The default flat launcher offers 64 queues per controller. Use `--queues 4` to exercise a smaller grant. One slot serves interactive commands. A busy source, an existing or reserved name, or a full background pool can cause a refusal. Let pending work finish before creating, renaming, deleting, changing quota, checking replicas or unmounting. Cancellation takes effect at a safe point. A publication in progress must finish. The flat profile keeps its quarantine and remount policy after a controller error. Automatic promotion requires the managed primary profile and a current healthy mirror.

## Verify and repeat

```sh
set -eu
(cd os43p && sha256sum -c SHA256SUMS)
python3 -B os43p/verify43p.py
python3 -B os43p/negative43p.py
python3 -B os43p/host43p.py
python3 -B os43p/allocation43p.py
python3 -B os43p/metadata43p.py
python3 -B -u os43p/run43p.py "$(mktemp -d)/fresh"
```

The verifier rebuilds the linked regions and checks the retained observations and screenshots. The negative tests remove or change evidence and require rejection. The host checks exercise unprivileged instructions, including the allocation routines for every worker. The final command runs all suites on disposable images, checks the R43-O archive and writes new logs. New identities, timings and completion order can vary. Use `--record` on the flow, wide, background, parallel, wave, failover, growth or replacement scripts only when deliberately replacing the corresponding reference PNGs.

[volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. The lab issuer builds and signs deployment-specific media. Do not commit private keys, firmware variables or persistent TPM state.
