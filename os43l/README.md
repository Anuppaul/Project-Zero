# R43-L · Two file jobs and 64-bit lengths

Open **Files** with **F9** and mount the user volume with **V**. Select a file and press **B** for a background copy or **H** for a background resize. Enter the new name or byte count. While that job runs, select another file and use **C** to copy, **S** to resize or **Enter** to read and edit. **F10** opens Search while both jobs run. **F9** returns to progress.

[Design and measurements](../research/R43-L.md) · [VM results](verified.log) · [Storage bytes](native43l.py) · [Desktop bytes](desktop43l.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

![Progress on two live writes in the QEMU desktop](parallel.png)

## Before using an existing volume

**The first committed file larger than 4,294,967,295 bytes upgrades the directory to `PZFSL001`.** Keep a backup and an R43-L resident that matches your deployment. The old maintenance service refuses the new directory even if you later shrink the file. This release has no downgrade tool. Use the disposable lab below for the example.

Large logical files can have holes. A hole reads as zeros and consumes no data pages. Copying and verification process the stored pages. A file still needs room for a contiguous replacement while the old version remains live. A small volume cannot hold 4 GiB of independent data. The two jobs share one NVMe controller and publish directory generations one at a time.

## Try a write beyond 4 GiB

Use a full checkout on Linux x86-64 with the [Q35 lab prerequisites](../os43h/README.md), Python 3.11 or newer with assertions, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm in TPM 2.0 mode, virt-firmware, signing tools and local sockets. Start at the repository root. Load `. vm-lab/env` if you installed the tools there. The launcher creates a private deployment with fresh identities. Keep the lab together and use test data.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43l/media43l.py prepare "$lab"
python3 -B -u os43l/media43l.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait --screen "$parent/files.png"
python3 -B -u os43l/media43l.py session "$lab" f9 v ret --screen "$parent/read.png"
python3 -B -u os43l/media43l.py session "$lab" f9 v s 4 2 9 4 9 6 7 3 0 3 ret ret f7 backspace backspace a 5 ret --screen "$parent/done.png"
python3 -B -u os43l/media43l.py session "$lab" f9 v ret f7 --screen "$parent/tail.png"
```

The first two sessions save and reopen `saved` in a file named `test`. The third changes its length to 4,294,967,303 bytes and saves `A5` at offset 4,294,967,302. The fourth should show `000000000000A5` at offset 4,294,967,296. Each read-only session should print the same TPM root as the preceding write session. See [the four-session test](demo43l.py) and [its output](demo.log).

For interactive input, run `python3 -B -u os43l/media43l.py session "$lab"` and type space-separated QEMU key names. A leading `+` sends a key without waiting for the usual operation result. Use `wait` to drain background work and `app:a` to send A to a client. End input to close. For a new pair of files, grow the quota first with **G**. The example deployment allows up to 51,386 pages.

## Controls

| Keys | Effect |
| --- | --- |
| Up, Down, Enter or row click | Select and open a file |
| B, H | Start a copy or resize and immediately return to the list |
| X in the list | Request cancellation of the B or H operation |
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

Two jobs can run at once. Start B or H first. The second job uses the regular asynchronous file path. A busy file, a reserved destination name or a third job is refused. Wait for both jobs before changing the directory with N, R or Delete, changing quota, checking replicas or unmounting. Progress counts physical pages for the current pass. A cancellation waits for a safe point and cannot undo a publication already in progress. Remount after a controller error.

## Verify and repeat

```sh
set -eu
(cd os43l && sha256sum -c SHA256SUMS)
python3 -B os43l/verify43l.py
python3 -B os43l/negative43l.py
python3 -B os43l/host43l.py
python3 -B -u os43l/parallel43l.py
python3 -B -u os43l/queues43l.py
python3 -B -u os43l/copies43l.py
python3 -B -u os43l/run43l.py "$(mktemp -d)/fresh"
```

The first checks rebuild the linked regions and audit the retained records, screenshots and deliberately altered observations. The host test executes unprivileged portions of the linked binary. The three individual VM runs exercise concurrent writes, held NVMe responses and concurrent copies. The last command runs the full suite with fresh media and logs, including destructive tests on disposable images. It also checks the previous archive. New identities, timings and progress captures will vary. Use `--record` on the flow, wide, background and parallel scripts only when intentionally replacing reference PNGs.

[volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. The lab issuer builds and signs deployment-specific media. Do not commit private keys, firmware variables or persistent TPM state.
