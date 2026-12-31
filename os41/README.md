# R41 · Native 2D display

[Architecture](../os31/TARGET-ARCHITECTURE.md) · [VM results and timings](../research/R41.md) · [Component offsets](components.json) · [Hashes](SHA256SUMS)

![Tally and Goals after restoring the SVGA II device, with the same Bengali message and a new count](resumed.png)

Project Zero now presents the same native desktop through a VMware SVGA II FIFO or a software framebuffer. The resident owns the device. The pinned compositor still renders the logical 640 × 480 scene, so an app can keep working when the display backend changes. All guest instructions are directly authored x86-64 bytes. The host places bytes, prepares disposable media and checks the VM.

## Try the desktop

Use the [R40 setup](../os40/README.md) with QEMU's vmware-svga and VGA devices. For an installed system set QEMU, OVMF_CODE, OVMF_VARS and SWTPM to the corresponding executable and firmware paths. Use Python with assertions enabled from the repository root. The interactive command needs a QEMU window backend.

```sh
(cd os41 && sha256sum -c SHA256SUMS)
lab=$(mktemp -d)/desktop
python os41/media41.py prepare "$lab"
python os41/media41.py check "$lab"
python os41/media41.py check "$lab" --vga
python os41/media41.py run "$lab"
```

Check compares a fresh launcher with its saved pixels. Run the checks before installing apps. The work disk, firmware variables and software TPM must stay together. The temporary ESP contains a disposable session key and is removed at orderly exit. Keep the whole lab private. Use [R40's publisher and staging instructions](../os40/README.md) with `os41/media41.py` for the new desktop.

| Action | Result |
| --- | --- |
| F1 | Open the [launcher](launcher.png). The header shows the scale and display policy. |
| S in the launcher | Switch between [640 × 480](small.png) and [1280 × 960](scaled.png). App coordinates stay logical. |
| G in the launcher | Switch between forced [CPU presentation](cpu.png) and automatic 2D selection. Auto tests the new pitch before submitting normal work. |
| R in the launcher | Reset the SVGA II engine, rebuild its queue and request acceleration again. |
| Esc | Return to the active app. |
| F12 | Restart the compositor independently of the device. |
| F4 | Open the native package manager. |

The SVGA II profile starts at 2×. Add `--vga` to run for standard VGA at 1×. Standard VGA supports both scales and reports GPU controls as unavailable. CPU recovery on SVGA II keeps the current scale when possible. A mode switch that fails validation gets one retry at 1× in software. The adapter must still support a working scanout.

## Verify

```sh
python os41/repro41.py
for n in 1 2 4 8
do
    python os41/check41.py "$n" || exit 1
done
python os41/check41.py 2 --vga
python os41/authority41.py
python os41/recovery41.py
python os40/check40.py 4
```

The first command regenerates the [display driver](gpu.bin) and [manager](shell.bin) and checks the saved evidence. These are linked slices of the resident. The other commands boot fresh VMs. The display checks require QEMU tracing with the vmware events, QMP, qtest, user networking and an emulated TPM. The harness reads guest state and device memory. Its fault tests change display registers on a disposable virtual device. Use synthetic data.

This gate covers QEMU's emulated 2D adapter, one screen and two integer scales. The timing results include input and scheduling costs. They show no consistent end-to-end speed advantage. Physical GPUs, 3D, fractional scaling and multi-monitor support require separate drivers and tests.
