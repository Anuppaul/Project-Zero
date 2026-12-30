# R31-I — native isolated network record service

Project Zero retains supervisor record fabric, protected task roots, IPC, ATA and PZFS. R31-I adds a bounded PCI Ethernet service directly in literal x86-64 bytes. Default image mounts PZFS without scripted changes; `--lab` mode exercises prior native filesystem workload. No Linux network runtime, compiler or assembler.

## Reproduce

Run `sh os31i/verify.sh` on Linux x86-64 with Python 3, QEMU system x86 and OVMF (existing environment settings respected). `python3 -B os31i/layout.py DIRECTORY` reproduces exact EFI and boot disk; `--lab` emits separate filesystem conformance image. Harness attaches NE2000 PCI to a private AF_UNIX socketpair with PXE ROM disabled. No host NIC, TAP, routing, public network or valuable disk attached. Uses disposable PZFS from R31-H fixture tooling.

## Device and protocol contract

- Unique RTL8029/NE2000 PCI identity admitted from PZDEV001 with Ethernet class, header type, I/O decode and bounded aligned BAR 0xc000–0xefe0. Fixed station MAC verified via PROM; no PCI config writes. Polling, masked NIC IRQ; on-card packet RAM transfer via PIO only, no bus-master guest-memory DMA.
- `net_init`, `net_rx` (length or signed negative error), `net_tx` (RAX length 60–1514), `net_close`. RX ring length, successor and producer distance checked; split copies at wrap. Hardware polls bounded; fault stops NIC, not resident OS.
- `svc_init`, `svc_frame` (RAX input frame length, positive response length or negative error), `svc_step` (one frame per resident poll). ARP for fixed destination and admitted peer, IPv4 header length 20/no fragmentation, fixed UDP destination port, mandatory valid nonzero UDP checksum, 0–512 byte payload. Exact checksums and zero padding. MAC/IP allowlist is an address filter, not cryptographic authentication; no routing, forwarding, remote commands or network-to-disk writes.

## Native records/ABI

R15 report; RBX/RBP/R12–R15 preserved. DCTL +0x1a1000, RX +0x1a2000, TX +0x1a3000, SCTL +0x1a4000, reserved +0x1a5000. Supervisor RW/NX, no user mapping or network syscall. CPU trace shows actual denial of CPL3 RX read and I/O-port access.

DCTL `PZNET001`: qwords from +8 state (0 offline, 1 online, 2 fault, 3 closed), I/O base, BDF, MAC, received frames/bytes, empty polls, RX errors, transmitted frames/bytes, TX errors, denied calls, status polls, on-card read/write operations, last signed result, ISR, last RX/TX lengths, close count, split-wrap count, boundary, current, packed header. PROM +0x100.

SCTL `PZNETS01`: qwords from +8 frames, ARP replies, UDP replies, policy refused, malformed, unsupported, checksum, length, driver errors, successful sends, idle polls, signed last frame/driver results. Refusals clear TX and never transmit; service counters saturate. Offline or faulted NIC leaves other services live.

## Verified boundary

Bounded isolated VM networking, not general internet or production networking. No TCP, IPv6, DHCP, DNS, TLS, physical NIC qualification, concurrent networking, general user socket ABI or cryptographic peer authentication. Fault injection confined to owned disposable emulated NIC. See actual logs `network_check.log`, `driver_check.log`, `lifecycle_check.log`, `netservice_check.log`, and `regression.log`.
