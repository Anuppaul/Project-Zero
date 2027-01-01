# R43-J · Mount a user volume in Files

Boot the signed desktop, press **F9** to open Files, then **V** to mount. The panel shows the committed directory, file lengths in bytes, pages in use and the current quota. It stays mounted across operations. Use **U** to return to the original desktop work disk. Ordinary boots use the installed release and a second NVMe namespace. They require neither the maintenance selector nor its mailbox.

[Results and limits](../research/R43-J.md) · [Verification report](verified.log) · [Guest storage](native43j.py) · [Guest desktop](desktop43j.py) · [Linked regions](components.json) · [Checksums](SHA256SUMS)

![Files showing a 2,097,217-byte file on the mounted volume](large.png)

## Run a private Q35 lab

Use a complete checkout and the [Q35 setup](../os43h/README.md) with Linux x86-64, Python 3.11 or newer with assertions enabled, Pillow, QEMU TCG, OVMF 4M Secure Boot, swtpm in TPM 2.0 mode, virt-firmware, the signing tools and loopback. Run from the project root. Load the existing environment with `. vm-lab/env` when using the project-local tools. Use temporary test data and a new private directory. Never give this fixture physical disks, production keys or an existing installation. Preserve the lab as a unit and keep its files private.

```sh
set -eu
parent="$(mktemp -d)"
lab="$parent/disk"
python3 -B -u os43j/media43j.py prepare "$lab"
python3 -B -u os43j/media43j.py session "$lab" f9 v n t e s t ret ret s a v e d ret --screen "$parent/files.png"
python3 -B -u os43j/media43j.py session "$lab" f9 v ret --screen "$parent/read.png"
```

Preparation issues fresh test identities, signs an R43-J resident, runs the R43-H replacement and formats the new user volume through the signed R43-I service. Each session starts a new VM. The first session writes `saved` into `test`. The second reads it after reboot. The launcher prints the panel state and TPM root. For a longer session use `python3 -B -u os43j/media43j.py session "$lab"` and send space-separated QEMU key names, one group per line. End input to close. Screen capture accepts a new output path in single-command mode. Keep this launcher in Files. Its work-disk fixture is immutable across sessions. The [independent process drill](drill.log) uses the same interface.

## Controls

| In Files | Action |
| --- | --- |
| F9, then V | Open Files and mount the expanded volume |
| Up, Down, Enter or click a row | Scroll through six visible rows and open the selected file |
| N, R, C | Create, rename or copy using a name of 1–63 bytes |
| S | Set length in bytes. Growth adds zeroes. Shrinking discards the suffix |
| Delete, Enter | Delete the selected file after checking its name |
| G | Grow the volume to a total number of 4 KiB pages within the partition |
| K | Verify both copies and repair readable single-copy damage |
| U or Esc in the list | Unmount and return to the work disk |
| Esc in a form | Discard the draft and return to the list |

The left-side controls also accept mouse clicks. The desktop accepts printable keyboard characters. The R43-I name rules forbid an initial dot or @, path separators and control bytes. The listing abbreviates long names. The editor and confirmation panels show both halves. The flat directory has 1,024 slots including any reserved snapshot.

| In a file | Action |
| --- | --- |
| Page Up / Page Down | Move by 64 bytes. On a full last window, Page Down reaches the append position |
| F6 / F7 | Jump to the first or last window |
| F4 | Enter a decimal byte position up to EOF and open the containing window |
| F2 | Show the current bytes as hex. Binary windows open in hex automatically |
| Home, End, arrows, Backspace, Delete | Edit the draft within the window |
| Enter | Verify and commit the whole file with the edited window |

![The 64-byte editor after a change at byte 1,048,576](middle.png)

A text window holds up to 64 printable bytes. Hex mode accepts up to 128 digits in pairs. A shorter **interior** edit zero-fills the rest of that window and preserves later bytes. An edit of the **last** window sets EOF at the end of the draft. Save or discard before moving. After a storage error, mount again to discover the committed generation before retrying. If Files reports a single directory copy or a replica read, use K to check the volume.

The initial quota is 16 pages. The default 393,221-sector lab permits **35,002 pages**. To exercise the file limit on an otherwise empty deployment, use G to enter 35002, create a file, then S to enter 67108864. A replacement needs a second free contiguous extent while the original remains live. Large saves block the desktop during verification and publication.

## Reproduce the evidence

```sh
set -eu
(cd os43j && sha256sum -c SHA256SUMS)
python3 -B os43j/verify43j.py
python3 -B os43j/negative43j.py
python3 -B os43j/host43j.py
python3 -B -u os43j/run43j.py "$(mktemp -d)/fresh"
```

The first checks use the retained evidence, rebuild the guest regions and run unprivileged instructions on the host. The last command starts new disposable VMs and writes logs into a new directory. It intentionally damages its own test images and kills its own QEMU processes. Each deployment has a unique identity. The checker rebuilds its linked storage region from the recorded profile. The four retained PNGs came from QEMU scanout. Use `flow43j.py --record` only to replace the checkout's reference captures deliberately.

The [storage region](volume.bin) uses public fixture constants. The [desktop region](shell.bin) is the pinned shell including prior functions. Both are linked code regions with relocations resolved inside the OS. Use the issuer above to make a bootable deployment. Existing R43-I releases require a newly signed resident to gain this interface. The older maintenance transfer limit remains 1 MiB. Keep larger files in the resident workflow.
