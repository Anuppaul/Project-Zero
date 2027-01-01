# R43-K · Keep using the desktop during file operations

Press **F9**, then **V** to mount the paired user volume. Start a file operation and open **F10** to search, **F11** for notifications, **Tab** for tasks or **F1** to launch an application. **F9** returns to progress or collects the result. The file manager keeps the result until you return.

[Implementation and measurements](../research/R43-K.md) · [VM checks](verified.log) · [Resident bytes](native43k.py) · [Desktop bytes](desktop43k.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

![Native Files showing 5,661 of 24,577 pages during a resize](background.png)

## Try a background resize across four sessions

Use a complete checkout on Linux x86-64 with the [Q35 lab prerequisites](../os43h/README.md), Python 3.11 or newer with assertions, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm 2.0 mode, virt-firmware, signing tools and loopback. From the repository root, load the project-local tools with `. vm-lab/env` if installed there. Use a fresh, private directory on a host with space for the images. The fixture generates disposable identities and signs its own resident. Keep lab files together and private. Use only test data.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43k/media43k.py prepare "$lab"
python3 -B -u os43k/media43k.py session "$lab" f9 v n t e s t ret ret s a v e d +ret wait --screen "$parent/files.png"
python3 -B -u os43k/media43k.py session "$lab" f9 v ret --screen "$parent/read.png"
python3 -B -u os43k/media43k.py session "$lab" f9 v g 5 1 3 8 6 ret s 1 0 0 6 6 3 4 1 9 +ret f10 g o wait f9 --screen "$parent/done.png"
python3 -B -u os43k/media43k.py session "$lab" f9 v ret f7 --screen "$parent/tail.png"
```

1. Save `saved` in a new file named `test`. Read it in the second session.
2. The third session grows the quota from 16 to 51,386 pages on the default 524,293-sector primary. It resizes the file to 100,663,419 bytes, searches for `go` while the disk is busy and waits for a notification. F9 retrieves the result.
3. The last session reopens the file and moves to the tail at byte 100,663,360. Compare the two pairs of printed TPM roots. Each read-only session should preserve its predecessor's root.

The [automated example](demo43k.py) exercises these commands in independent processes. [Recorded output](demo.log) includes the desktop mode, generation, focus, status and page count. In interactive mode, run `python3 -B -u os43k/media43k.py session "$lab"` and type space-separated QEMU key names. End input to close. The launcher sends USB input to the guest. A leading `+` skips waiting for a file result. Keys while busy go straight to the desktop. Use `wait` for the next result and `app:a` to send A to a running client. The launcher keeps the original work disk immutable between sessions.

## Controls and limits

| Keys | Action |
| --- | --- |
| Up, Down, Enter or row click | Select and open a file on the mounted volume |
| N, R, C, Delete | Create, rename, copy or confirm removal |
| G, S | Grow the volume to a number of 4 KiB pages or resize the selected file in bytes |
| K, U | Verify and repair single-copy damage or unmount |
| F2, F4, F6, F7 | Hex view, byte seek, first window, last window |
| Page Up, Page Down | Move in 64-byte windows. Save or discard a changed draft first |
| Enter, Esc | Confirm a form or save a window, discard the draft or leave the list |
| X during progress | Request cancellation of open, seek, save, resize or copy before directory publication |
| F1, F10, F11, Tab, F9 | Switch away from the job or return to Files |

The [R43-J editor rules](../os43j/README.md#controls) still apply. File lengths now use the unsigned 32-bit field up to **4,294,967,295 bytes**. Each file needs at least one page. The free, contiguous space needed for a replacement must coexist with the previous allocation. The VM tests include a persistent **134,217,729-byte** file. The maximum length was exercised in host arithmetic and streaming checks only.

One volume request can be queued, running or waiting for collection. The file manager serializes updates. File reads still verify the full extent. A save writes and checks both complete copies. The page bar measures the current pass. Reaching the last page can precede final verification and TPM publication. A cancelled save retains the draft. A cancelled seek returns to the directory. If the controller reports an error, remount to discover the committed generation. The older maintenance mailbox remains limited to 1 MiB. Use the signed R43-K resident for large files.

![Notes in front while the resize runs](application.png)

## Verify or rerun

```sh
set -eu
(cd os43k && sha256sum -c SHA256SUMS)
python3 -B os43k/verify43k.py
python3 -B os43k/negative43k.py
python3 -B os43k/host43k.py
python3 -B -u os43k/run43k.py "$(mktemp -d)/fresh"
```

The first two Python checks rebuild the guest regions, inspect the retained evidence and challenge the verifier with modified records. The host test executes unprivileged portions of the same linked bytes and hashes a 4 GiB stream with bounded memory. The last command runs the previous archive checks, native host checks and fresh VM tests. It intentionally interrupts its own guests and damages disposable test images. New identities, timings and progress captures will differ. Only `flow43k.py --record` and `background43k.py --record` replace the corresponding reference PNGs.

[volume.bin](volume.bin) and [shell.bin](shell.bin) are linked regions for inspection. Use the preparation command to issue new bootable media. The release binds the deployment identity and geometry. No private key or persistent TPM state belongs in this directory.
