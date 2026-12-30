# Project Zero OS — R31-A

For the current resident VM image, see [R31-B](../os31b/) and its [boot evidence](../research/R31-B.md). This directory preserves the R31-A preboot milestone.

First original native record-plane foundation. [Architecture and gates](ARCHITECTURE.md). Run `sh os31/verify.sh` from repository root for external deterministic rebuild and actual native host execution. No compiler or assembler is used.

- `BOOTX64.EFI`: integrated x86-64 PE32+ EFI application. Native bridge validates the firmware snapshot, invokes the memory summary, and tests actual permission-gated enqueue and deterministic event selection. Returns status to firmware, never exits Boot Services.
- `project-zero-r31a.img.gz`: deterministic 64 MiB GPT + FAT32 ESP image, containing exact EFI/BOOT/BOOTX64.EFI.
- `memory.bin`, `authority.bin`, `schedule.bin`, `dispatch.bin`, `payload.bin`: native callable pieces. See [contracts](ABI.md), [authority ABI](../os31-authority/ABI.md), [scheduler ABI](../os31-schedule/ABI.md), [UEFI ABI](../os31-boot/README.md).

At the R31-A checkpoint the cloud lacked QEMU and OVMF, so firmware boot was recorded as NOT_RUN. This is not yet a resident operating system, and successful PE host execution with synthetic firmware callbacks cannot certify firmware boot.

## Optional historical R31-A return-status check

In a disposable x86-64 UEFI virtual machine, use non-Secure-Boot OVMF for this unsigned lab artifact. Never write the image to a physical disk. Verify SHA256SUMS, decompress into a fresh scratch image, attach it as a VM disk with no production disk attached and boot using the firmware's EFI boot menu. One possible QEMU launch (paths to locally installed code and a **copied** variable store must be selected by the operator):

```sh
gzip -dc os31/project-zero-r31a.img.gz > r31a-lab.img
# Use a COPY of matching OVMF_VARS.fd, not the system template.
qemu-system-x86_64 -machine q35,accel=tcg -m 512 \
  -drive if=pflash,format=raw,readonly=on,file=/path/to/OVMF_CODE.fd \
  -drive if=pflash,format=raw,file=/path/to/copied_OVMF_VARS.fd \
  -drive format=raw,file=r31a-lab.img,snapshot=on -boot menu=on
```

For a genuine success witness, launch the file from an authorized UEFI shell (`fs0:\EFI\BOOT\BOOTX64.EFI`, actual mapping may differ), capture the exact EFI return status (`echo %lasterror%`) and environment identity; initial banner alone does not establish success. Firmware returning to shell is expected. Do not infer ExitBootServices or resident operation.
