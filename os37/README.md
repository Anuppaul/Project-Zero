# R37 · Project Zero desktop

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [Measurements](../research/R37.md) · [Checksums](SHA256SUMS)

![Project Zero launcher captured from VGA](launcher.png)

The native launcher opens signed applications. The top bar shows the focused window, running count and unread indicator. Open Tasks to change focus or close a window. Files and Search operate on the same PZFS volume. Notifications include app actions and the results of file operations. The shell runs in a dedicated Ring 3 address space and sends bounded display records to the native CPU compositor.

## Try the desktop

Use a Linux x86-64 host with the [R33-E VM lab](../os33e/README.md) configured, including QEMU x86-64, OVMF and swtpm. Use Python 3 with assertions, cryptography, Pillow, fontTools and libharfbuzz for the host tools and reference checks. Run these commands from the repository root. Give the lab a fresh private directory outside the checkout. The interactive command requires a QEMU build with a working local window backend.

```sh
(cd os37 && sha256sum -c SHA256SUMS)
python os37/media37.py prepare "$HOME/pz-r37-vm"
python os37/media37.py check "$HOME/pz-r37-vm"
python os37/media37.py run "$HOME/pz-r37-vm"
```

Preparation refuses an existing directory. It boots the signed catalog import, then stages the two pinned packages and user fixtures on a copy of that drive once. The check boots headless, compares the launcher pixels and exits. Use only the last command for later sessions. Keep the lab disk, firmware variables and emulated TPM together. Never use production disks or a physical TPM for this fixture. Wait for a save confirmation before closing QEMU. Use one VM per directory.

![Notes and Goals with the taskbar](desktop.png)

| Key | Action |
| --- | --- |
| F1 | Open the launcher. Select a signed application to launch or refocus it. |
| Tab | Open [Tasks](tasks.png). Enter activates a window. Delete closes it. |
| F9 | Open [Files](files.png) at Home. Enter opens the selected item. Backspace goes up. |
| N, D, R in Files | Create a file, make a directory, rename the selection. |
| Delete in Files | Request removal. Confirm with Enter or cancel with Esc. Directories must be empty. |
| F10 | [Search](search.png) eligible app names, file and folder names and file contents across directories. Enter opens a match. |
| F11 | Read [notifications](inbox.png). Enter dismisses one. Delete clears the history. |
| Up, Down | Select a result and scroll the six-row view. |
| Left, Right, Home, End | Move the caret within a search, name or file. |
| F3, Backspace, Delete | Toggle the alternate US keyboard layer, erase before the caret, erase at the caret. |
| Enter in a file or name | Save the edit or apply the operation. |
| Esc | Cancel an edit, return to the app, or close the focused app when the shell is hidden. The last close returns to the launcher. |
| F12 | Restart the compositor while keeping the current session. |

Opening another panel abandons uncommitted shell edits. Save with Enter first. Files offers five user records on the current volume, including directories. Three are initially occupied. Each name takes 1–32 bytes and each file holds up to 192 bytes. The shell editor and substring search use printable ASCII with case folding for A–Z. The signed clients retain [R36 English and Bengali editing](../os36/README.md). F7 in Notes captures or restores a note in memory. In Goals it toggles completion. File commits persist across boots. Running windows, drafts, app state and the six latest notifications are session-local.

## Native boundaries

[The shell](shell37.py), [resident extensions](resident37.py), [compositor](overlay37.py) and [app callbacks](programs37.py) place literal x86-64 bytes and relative references. [Panel templates](panels.py) are static data. [shell.bin](shell.bin) starts at 0x8000004000 in slot 1. [compositor.bin](compositor.bin) is the normal worker at offset 0x100 of slot 0's code page. Both depend on this resident ABI. Guest execution needs no Python, compiler, assembler, Xorg, Wayland, GTK or Pango.

INT 80h uses RAX for the operation. Only the pinned manager presents object 16 and generation 1 in RCX and RDX for 0x3b–0x3e. Its grant mask is 0x1030. Existing 0x27 and 0x28 launch and retire applications. Registry administration stays outside the shell. U is the private data page at 0x8000001000.

| Operation | Contract |
| --- | --- |
| 0x3b | Copy five file records to U+0x400, 32 filtered package IDs to U+0x900, live task identity and generation pairs to U+0x9a0, focus and count to U+0xa80. RBX=1 refreshes only. A normal read dequeues one key or one app event at U+0xa90. |
| 0x3c | Publish 32 records from 0x8000003000. Each has four u16 geometry fields, two u32 colors and 48 text bytes. The top foreground byte selects double scale. Only the compositor maps the frozen snapshot. |
| 0x3d | Raise slot RBX if RSI matches its current nonzero window generation. Clear stale client input. |
| 0x3e | Apply the PZFS transaction selected by U+0x80, from 6 through 10 for create, mkdir, rename, write and remove. Parent, length and item are u32 fields at 0x88, 0x90 and 0x94. Payload starts at 0x100. Records 2 and 3 are reserved for boot. |
| 0x3f | A live GUI app presents its own slot and generation in RCX and RDX, and 0 or 1 in RBX. The resident takes the package ID from the authenticated slot. The queue holds eight events. A full queue returns −11. |

Global shell keys take keyboard ownership before queueing. The shell queue holds 16 keys. An overflow increments the drop counter. The worker receives a frozen plane and clips drawing to the compositor damage region. A shell update invalidates the whole 640 × 480 frame. Signed clients still submit incremental controls. A shell restart after its own fault and pointer support are outside this test.

## Reproduce the checks

```sh
python os37/repro.py
python -u os37/check37.py 1
python -u os37/check37.py 2 --fault
python -u os37/check37.py 4 --fault
python -u os37/check37.py 8
python -u os37/isolation.py
python -u os36/check36.py 4 --fault
```

The offline replay checks stored receipts. The VM commands create fresh temporary lab instances. Add `--artifacts` to the four-CPU R37 test and the isolation test in a scratch copy to refresh screenshots. The display checks read VGA and the back buffer independently. The model uses an independent layout implementation and shares the shell glyph masks and static labels. The inherited bilingual reference uses host HarfBuzz. No host process handles the guest's keyboard logic, search, rendering or file transactions.
