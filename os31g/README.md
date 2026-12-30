# R31-G — native record-based device fabric

**OS-07 bounded profile:** single bootstrap CPU, x86-64 UEFI/OVMF, QEMU TCG i440FX/PIIX legacy IDE with a separate disposable 2 MiB ATA data volume, COM1 and i8042 keyboard. Device control, discovery, storage commands, typed input events and console delivery are literal x86-64 machine code. Python performs byte layout/relocation, PE/GPT packaging, creation of disposable fixture files and external verification only. No compiler, assembler, Linux kernel or interpreter in the resident runtime.

## Boot and replay

Use a disposable VM only. From this directory, create a new regular data fixture file (never use a physical disk or the boot image as the data fixture):

```sh
gzip -dk project-zero-r31g.img.gz
python3 -B fixture.py work.img
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
qemu-system-x86_64 -machine pc,accel=tcg -cpu qemu64,+nx -m 256 \
  -nodefaults -display none -nic none -no-reboot -serial stdio \
  -drive if=pflash,unit=0,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,unit=1,format=raw,file=vars.fd \
  -drive format=raw,if=ide,index=0,snapshot=on,file=project-zero-r31g.img \
  -drive format=raw,if=ide,index=2,cache=writeback,file=work.img
```

The native probe reads and writes the specifically admitted fixture sectors 8 and 9, then flushes and closes the block service. Manual stdin is COM1. PS/2 tests use QMP device input in the external replay. The image intentionally refuses unsupported or missing device profiles, including q35 without an admitted legacy controller. The fixture generator refuses to overwrite an existing file. Boot drive is primary master, the own-volume write target is secondary master. The test harness creates and deletes only temporary regular files.

From repository root run `sh os31g/verify.sh`; it includes all R31-A–F regressions, byte-exact image rebuild, independent 256/512 MiB device VM integration, three PCI topology/configuration replays, seven block replays, and keyboard/console and reusable-queue tests. Configure QEMU, OVMF_CODE, OVMF_VARS and optionally QEMU_DATA for local installation. Run `sha256sum -c SHA256SUMS` from this directory. Standalone verifier logs are included.

## Architecture: trusted device records, not a conventional device ABI

R31-F's protected task identity, IPC, per-task roots and memory guards are inherited byte-for-byte from their emitters. The kernel device session runs after the task cohort is independently admitted. No Ring 3 port authority, user device pointer or untrusted driver load is introduced. Devices are represented by typed, kernel-owned records; a bounded service validates a specific resource contract before acting. The console resident event plane uses the pre-existing authorized serial record transaction and a new independent typed keyboard ring and mailbox.

All new data is supervisor-only RW/NX. Data extent 0x19c000. Report-relative regions:

| Offset | Size | Record |
|---|---:|---|
| 0x192000 | 12 KiB | PZDEV001 PCI inventory/table |
| 0x195000 | 4 KiB | PZATA001 block control record |
| 0x196000 | 4 KiB | Fixed trusted ATA transfer buffer (512 significant bytes) |
| 0x197000 | 4 KiB | IDENTIFY DEVICE 512 raw bytes |
| 0x198000 | 4 KiB | Seven captured sector witnesses |
| 0x199000 | 4 KiB | PZCON001 console control, typed mailbox and live ring |
| 0x19a000 | 8 KiB | First 256 retained audit events |

### PCI discovery

`dev_discover` scans all 256 bus-0 BDFs using native PCI mechanism 1, reads function config dwords, preserves CF8 address latch and never writes CFC. Inventory is ordered by BDF. Header qwords after magic: present count, compatible count, accepted CF8 address, signed status, scanned count, accepted ID/class/command/header/IDETIM dwords zero-extended. Table begins +0x100, stride 44 bytes: eleven u32 (CF8 base, vendor/device, class/progIF/revision, command/status, header, six raw BAR dwords). Unique accepted Intel PIIX3/PIIX4 IDE class 0101, type 0, secondary compatibility mode, I/O enabled and secondary IDE timing decode enabled. Return 0 accepted, -19 absent, -17 ambiguous, -22 already initialized. No ATA ports accessed unless unique admission passes.

### ATA PIO service

Native `blk_init/read/write/flush/close/probe` operates only on approved compatibility secondary master. R15 is trusted report base; read/write use scalar LBA in RAX and fixed trusted buffer at +0x196000. IDENTIFY must establish ATA/LBA28, 512-byte logical sectors and exactly 4096 sectors. Volume header PZBLK001 with geometry and fixture ID is read-only; initial witness sectors checked before any writes. Read contract LBA 0..4095, write contract only LBA8/9 for this lab. No caller pointer or boot-drive access. Requests use bounded status waits and error checks. Invalid range/target refusal -22, detached -19, device failure -5. Explicit flush and close; close clears the transfer buffer. The native probe performs seven reads, two writes and one flush, and eight range/closed denials before readiness admission. Repeat boot accepts previously verified target-sector patterns and writes the same expected values. Header, other sectors and boot image remain unchanged.

PZATA001 qwords after magic: lifecycle state (probing 1/attached 2/closed 3/fault 4), capacity, logical sector bytes, successful reads/writes/flushes, denials, command count, status-read count, last status/result, verification mask, last LBA, detach count, dirty. Separate evidence stores exact header, LBA1, last LBA, initial LBA8/9, final readbacks of LBA8/9. Independent QMP counts distinguish actual guest writes and flush from firmware reads.

### Console and input

COM1 scratch-register presence and configuration readback, 115200 8N1, bounded TX wait, UART status and RX/TX accounting. Console stays active for the resident lifetime. Missing COM1 or i8042 prevents readiness. Keyboard controller port configuration is read back, IRQ1 disabled for polling; keyboard set 2 selected through acknowledged commands, controller translation produces set 1. Native poll handles at most eight bytes per turn, ordinary and E0 make/break and complete E1 Pause, rejects invalid/status-marked bytes and tracks explicit errors. Typed record qwords: sequence, final raw scan byte, key (E0 flag in high byte or Pause 0x245), flags (1 make/2 break, 4 extended, 8 Pause). This is physical key identity and edge, not a Unicode/text layout.

PZCON001 after magic: flags, RX, TX, last LSR, last RX, UART errors, i8042 status, raw keyboard count, retained count, audit drops, keyboard errors, prefix, config, command ACKs, audit overflow; total typed seq at +128, head/tail at +136/+144, ring-full drops +152, empty refusals +160, delivered +168, latest typed mailbox +176..207. 16x32-byte ring slots at +0x200, reused modulo 16. Native `console_take` returns 0 with a typed mailbox event, clears consumed slot and advances head; empty -11 leaves mailbox intact, malformed metadata -22. Audit capacity 256 is independent of the live reusable ring; marked audit overflow does not interrupt delivery. Ring full explicitly drops the new event and increments its own counter. Resident consumes during normal polling; keyboard events do not impersonate serial records. COM1 remains the system console until halt.

## Scope and acceptance

Actual QEMU live configuration, CPU and RAM oracles, full data disk readback and backend statistics validate device behavior. Ambiguous topology fixture uses external configuration of two virtual IDE controllers; production discovery remains read-only. An injected QEMU backend write EIO returns native failure and leaves the data disk unchanged. Positive disk writes are restricted to a known disposable volume, not arbitrary disks. The separate input oracle tests hardware key events beyond retained audit capacity, and native host-only ring tests check full/reuse/malformed records. Host synthetic queue tests are not claimed as hardware execution.

This gate is bounded: no PCI bridge traversal or hot-plug, dynamic device binding, generic filesystem, AHCI/NVMe/USB/DMA, universal keyboard/text layout, runtime console rebind/close/reopen, or real-hardware certification. Filesystem and crash recovery are OS-08; general devices and production qualification remain future work. [Research](../research/R31-G.md) · [Full actual evidence](verification.log) · [OS ledger](../os31/ARCHITECTURE.md).
