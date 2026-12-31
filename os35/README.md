# R35 native compositor

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [Evidence](../research/R35.md) · [Rebuild log](repro.log) · [Checksums](SHA256SUMS)

![Signed clients on the VM VGA display after Tab](tab.png)

## Service boundary

The [R35 image](desktop.py) extends [R34](../os34/README.md). The pinned worker retains its startup SDK checks and enters the [compositor](render.py) in its own Ring 3 address space. The loader places the image-bound extension at offset 256 of that worker's code page before sealing the supervisor mapping and publishing user RX. The signed application code and the compositor execute hand-authored machine bytes. Python lays out bytes, resolves displacements and runs external tests.

The [window authority](scene.py) runs under the existing service ticket for requests. It authenticates the running slot, root, loader receipt and live capability. It retains one surface per granted application, up to 14. The live scene, immutable snapshot and service counters occupy three supervisor pages beginning at report offset 0x419000. Only the compositor also sees the snapshot at user address 0x8000004000 (RO/NX) and 300 temporary output pages beginning at 0x8000010000 (RW/NX). The hardware framebuffer stays supervisor-only. Clients never map those buffers.

## Window ABI

The signed v6 permission mask gains bit 0x08 for the window endpoint. Older masks retain their existing meaning. Use fresh R35 boot records. The pinned slot-zero package differs from R34. The catalog and TPM binding layout remain v6.

Issue INT 80h with the operation in RAX, the caller's own slot in RCX and its current generation in RDX. The loader places slot and generation at private offsets 16 and 0 respectively. The argument block starts at 0x8000001100. Fields are little-endian u32 except the title. Coordinates are unsigned. A successful mutation returns zero.

| RAX | Request | Contract |
| --- | --- | --- |
| 0x30 | Acquire | Pinned compositor only. Zero means idle. Otherwise RAX is the revision of the sole immutable frame in flight. |
| 0x31 | Present | Pinned compositor only. RBX must equal the acquired revision. |
| 0x32 | Open | x, y, width, height, background 0x00RRGGBB and 12 title bytes. A–Z glyphs, spaces elsewhere. |
| 0x33 | Replace fill | RBX index 0–7. Client-relative x, y, width, height and RGB. Higher indices paint last. |
| 0x34 | Set geometry | x, y, width and height. Origin at or below row 34. Minimum 144×68. Include the six-pixel shadow within 640×480. |
| 0x35 | Close | Retires the caller's own surface without killing its task. |
| 0x36 | Read key | Focus owner only. Returns a positive PS/2 make code, including extended codes. |
| 0x37 | Erase fill | RBX index 0–7. Removes a retained primitive. |

Client content begins at window offset (4,28) and ends four pixels inside the right and bottom borders. A fill must have a positive size no greater than the screen and its origin must be inside the screen coordinate range. Rendering clips retained fills to the current client area. Error returns include −13 for denied authority, −22 for bad geometry or index, −17 for duplicate open, −2 for an absent window, −11 for an empty event queue or cancelled frame and −19 for unavailable video.

## Presentation and recovery

The first window takes focus. Further opens go to the bottom. Tab raises the bottom window, changes focus and clears pending input. Only make events enter the 16-entry FIFO. A full queue drops the newest event and counts the drop. Closing the foreground window raises the next surviving window. The resident also removes windows after their owner's death or loss of authority.

The resident unions old and new half-open damage bounds, including shadows. Acquisition copies the live page and starts a fresh dirty region. The CPU renderer redraws the desktop and intersecting layers in stacking order. The supervisor copies just the damaged row spans into VGA memory. Submissions during rendering remain pending. Retirement cancels a frame in flight and forces a full repaint. There is no atomic vsync page flip guarantee.

F12 requests a clean restart. On a terminal service fault the resident waits for the joined scheduling boundary, cancels the frame, scrubs the service's writable state and restores its entry context. It preserves the client address spaces and live records. A successful presentation resets the consecutive-fault count. After two unsuccessful automatic retries, the third fault parks the service in state 5, flushes keyboard input and clears the display. F12 rearms the service. The test-only fault profiles deliberately execute UD2 after rendering the background. Normal images use the orderly completion syscall for the restart request.

## Reproduction

Use the [existing VM lab](../os33e/README.md), Python with assertions, cryptography and Pillow, plus the Q35 enrollment tools. Pillow is used only by the external pixel oracle and screenshot capture. Run from the repository root. The first commands verify the archive. The later commands boot disposable guests.

```sh
(cd os35 && sha256sum -c SHA256SUMS)
python os35/repro.py
python -u os35/check_ui.py 1 --exit
python -u os35/check_ui.py 2 --fault --exit
python -u os35/check_ui.py 4 --fault
python -u os35/check_ui.py 8
python -u os35/burst.py
python -u os35/catalog_repeat.py
python -u os35/regression.py 4
python -u os35/enrolled.py
```

The UI harness first boots the guest to import the signed packages and key policy. Its second boot uses the same catalog and TPM state. The signed clients exercise arrows, +/−, A or B for a fill update, C for clipping, E for erasure, Esc for window close, D for exit and X for a test client fault. The third signed client lacks a window grant.

For a new archive, redirect stdout and stderr to cpu1.log, cpu2.log, cpu4.log, cpu8.log, burst.log, repeat.log, regression.log and enrolled.log respectively in a disposable copy of os35. Add --artifacts to the eight-CPU run to capture the three PNGs. Rerun repro.py to compare the new logs. The original manifest covers the published observations.
