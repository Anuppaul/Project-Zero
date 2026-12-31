# R38 · Native device drivers

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [VM evidence](../research/R38.md) · [Binary layout](components.json) · [Checksums](SHA256SUMS)

![Mouse-controlled Notes and Goals in the Project Zero VM](action.png)

The R37 desktop now takes USB keyboard and relative mouse input. It can play and capture short stereo buffers, save a draft to a dedicated NVMe namespace and read it back after a cold boot. All of this logic executes as direct x86-64 instructions after UEFI handoff. Host tools provide image placement, the VM devices, test media and independent checks.

## Start a private VM

Use the [R37 host prerequisites](../os37/README.md), a Linux x86-64 verification host and QEMU with piix3-usb-uhci, usb-kbd, usb-mouse, AC97, nvme, ALSA and WAV support. The duplex test requires the ALSA file and null plugins. Keep Python assertions enabled. Configure QEMU, QEMU_DATA, QEMU_MODULE_DIR, OVMF_CODE, OVMF_VARS and SWTPM for the local lab. From the repository root run the following commands.

```sh
(cd os38 && sha256sum -c SHA256SUMS)
python os38/media38.py prepare "$HOME/pz-r38-vm"
python os38/media38.py check "$HOME/pz-r38-vm"
python os38/media38.py run "$HOME/pz-r38-vm"
```

Prepare requires a new private directory. The helper provisions signed test packages, a separate 8 MiB NVMe image and a synthetic audio source. Check boots headless and verifies the launcher pixels. Run opens a local QEMU window when a window backend is installed. Use only run for later sessions. Keep the images, audio configuration and swtpm state together at the original path. Use one VM at a time per directory. Never use physical disks or a real TPM with these lab fixtures.

Interactive playback goes to render.raw in the lab directory by default. Add `--speakers` to run to use the host's default ALSA output. Start with a low volume. Input is always a synthetic fixture in this helper. The WAV-only automated launch has no input voice. [The duplex run](duplex.log) uses a separate ALSA file source and sink.

## Controls

| Input | Result |
| --- | --- |
| Mouse movement | Move the clipped gold cursor. |
| Left button | Open a top-bar panel, select a sidebar section or open a list item. Click an application to focus it. Click a focused R36 button to activate it. |
| Right button, wheel | Send Esc or the corresponding up/down input through the active route. |
| USB keyboard | Use the [R37 shortcuts](../os37/README.md). The resident processes new HID usages, supports Shift via the alternate layer and retains the PS/2 fallback. |
| F5, F6 in a shell panel | Play a short stereo test pulse or stop audio. |
| F7 in a shell panel | Request a 4,096-frame line capture and replay it. Use the ALSA configuration. |
| F8 in a shell panel | Reinitialize attached controllers, re-enumerate USB ports and reopen the NVMe queues. |
| F2 in Edit file | Overwrite the single NVMe draft with the current text, flush and verify the full sector. |
| F4 in Edit file | Replace the editor buffer with a valid NVMe draft. Enter commits it to PZFS. Esc cancels. |

To exercise both storage paths, press F9, Down and Enter to open agenda. Append text, press F2 and wait for [the verified save](save.png). Make another edit and press F4. The previously exported bytes should return. Reboot the same lab, open agenda and press F4 to [load the NVMe copy](cold.png). Normal PZFS commits and application registration retain their existing storage paths.

## Ownership and contracts

[board.py](board.py) validates the existing PCI bus-zero inventory, class, device identity, BAR type, decode and bus-master flags. The BSP polls at a joined scheduler boundary. The authenticated shell uses the existing 0x3e gate with a private u32 selector at U+0xd8. Zero retains ordinary PZFS dispatch. Selectors 1–6 request export, import, playback, reset, stop and capture. The manager clears the selector after return. Ordinary clients cannot use that gate. The resident uses fixed buffers and lengths. No app supplies a physical address, LBA, port or descriptor address.

| Resident offset from D = data + 0x427000 | Owner and use |
| --- | --- |
| 0x0000 | Board inventory, status, per-port and queue state |
| 0x1000–0x3fff | UHCI frame list, transfer descriptors, setup packets and HID reports |
| 0x4000 | Supervisor page table for a 64-bit NVMe BAR mapped at 0x110000000 |
| 0x5000–0xbfff | Admin and I/O queues, Identify data, sector transfer and verification |
| 0xc000–0x16fff | AC’97 output descriptors, PCM, silent tail, input descriptor and capture buffer |
| 0x17000 | Reserved. The compositor workspace starts at D + 0x18000. |

- [USB](usb38.py) resets a PIIX3 UHCI host and uses both full-speed root ports. The controller walks a 1,024-entry frame list. Enumeration reads endpoint-zero size, device and configuration descriptors, assigns addresses and selects HID report protocol. The admitted layout has one boot HID interface, interrupt IN endpoint 1 and eight-byte keyboard or three/four-byte mouse reports. Each endpoint has its own queue head, data toggle and report buffer. A disconnect unlinks it and clears input state. [HID routing](hid38.py) filters repeated usages, hit-tests front to back and feeds the resident focus route. The [compositor](ui38.py) draws the cursor from the immutable scene.
- [AC’97](sound38.py) uses the Intel 8086:2415 mixer and bus-master ports. Eight payload descriptors at 48 kHz carry signed 16-bit interleaved stereo. Two more carry silence so the last samples drain before stop. A separate input descriptor receives line data. F7 requests capture, while completion is recorded asynchronously. The polling limit stops a stalled capture.
- [NVMe](storage38.py) uses the QEMU 1b36:0010 controller with a high 64-bit BAR and four-byte doorbell stride. The resident disables the controller, waits for readiness changes, identifies controller and namespace 1, creates a 16-entry I/O queue pair and checks CID, queue ID, phase and completion status. One command is outstanding at a time. It admits serial PZ38-LAB, 16,384 sectors of 512 bytes, zero metadata and a zero-padded PZNV0038 marker at LBA 0. LBA 8 contains PZNOTE38, a little-endian u32 length, four reserved bytes, up to 192 text bytes, zero padding and a CRC-32 over bytes 0–507. The CRC detects accidental changes. It provides no authentication. A failed write remains uncertain until read back. The driver refuses further storage operations after a command error until reset.
- [drivers.bin](drivers.bin), [shell.bin](shell.bin) and [compositor.bin](compositor.bin) are byte-exact extracts for this image. The driver block uses resident-relative calls. It must be placed at the recorded RVA with its matching surrounding image.

## Verification

```sh
python os38/repro.py
python -u os38/check38.py 1
python -u os38/check38.py 2
python -u os38/check38.py 4 --artifacts
python -u os38/check38.py 8
for test in duplex missing corrupt unmarked readonly
do
  python -u os38/edges38.py "$test"
done
python -u os37/check37.py 4 --fault
```

Replay checks the archived observations. The other commands boot fresh disposable guests. Use a scratch checkout for `--artifacts`, which refreshes the PNGs. Only the four-vCPU main session injects a compositor exception. Other F12 tests use orderly restart. Hardware runs require swtpm. The archived QEMU version is 10.0.13.

This is a bounded VM driver profile. The physical machine, xHCI, hubs, arbitrary USB layouts, HDA, continuous audio streaming, PCI surprise removal, IOMMU enforcement and a general NVMe filesystem remain outside it. The input profile handles relative motion, wheel and clicks. It does not implement dragging or pointer capture. Keep DMA under trusted ownership until hardware isolation is available.
