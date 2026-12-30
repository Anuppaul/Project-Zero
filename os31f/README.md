# R31-F — native trusted authority and IPC

**OS-06 profile:** single bootstrap CPU, x86-64 UEFI/OVMF, QEMU TCG, R31-E integer-only fixed ten-task cohort, two bounded nonblocking IPC endpoints. Literal x86-64 runtime; Python only performs byte placement, explicit relocations, PE/GPT/FAT32 packaging and external verification. No compiler, assembler, Linux kernel or interpreter in resident execution.

## Boot and replay

Use a disposable VM with no host-disk passthrough. Decompress the image, copy fresh writable OVMF VARS, and boot (adjust paths):

```sh
gzip -dk project-zero-r31f.img.gz
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
qemu-system-x86_64 -machine q35,accel=tcg -cpu qemu64,+nx -m 256 \
  -nodefaults -display none -nic none -no-reboot -serial stdio \
  -drive if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,unit=1,file=vars.fd \
  -drive if=none,format=raw,id=esp,snapshot=on,file=project-zero-r31f.img \
  -device virtio-blk-pci,drive=esp,bootindex=1
```

From repository root run `sh os31f/verify.sh` for R31-A–E regression, deterministic rebuild, native initialization and ready-gate corruption tests, independent VM integration and capacity refusal. Set QEMU, OVMF_CODE, OVMF_VARS and optionally QEMU_DATA to installed paths. From this directory `sha256sum -c SHA256SUMS` checks committed files. Run `python3 -B os31f/session_bench.py` for three full task-session VM timing samples (not IPC-call latency).

## Native authority and ABI

The native scheduler verifies the hardware Ring 3 frame, current running task and CR3. The IPC dispatcher independently rederives the current subject from protected scheduler control, verifies scheduler magic/active state, subject bounds, corresponding running-state task record, expected root and actual CR3. User RSI is advisory, never authoritative. All IPC state is supervisor-only RW/NX. No user-supplied pointer is dereferenced. IPC executes with interrupts cleared on a single CPU; NMI uses its separate stack and does not access IPC.

Each initial endpoint epoch is 1. SEND=1, RECEIVE=2, REVOKE=4.

| Endpoint | Subject 0 | Subject 1 | Subjects 2–9 |
|---|---|---|---|
| 0 | RECEIVE + REVOKE | SEND | none |
| 1 | RECEIVE | SEND | none |

Handle = unsigned `(epoch << 32) | endpoint`; a generation-bound reference, **not** a secret bearer token. Rights are checked against authenticated subject. Capacity four messages per endpoint; each message has sender, payload (64-bit scalar), sequence starting 1 and epoch. Nonblocking retry uses normal round-robin scheduling. No blocking wait or user grant operation.

INT80: RAX opcode/return, RBX operand. Successful receive changes RDX, RSI, RDI; otherwise registers except RAX preserved. Scheduler retains yield (1), finish (2) and unknown opcode (-38).

| RAX | Operation | RBX | Other input | Success |
|---|---|---|---|---|
| 0x10 | OPEN | endpoint 0 or 1 | — | RAX handle if any right |
| 0x11 | SEND | handle | RDX payload; RSI advisory claim | RAX=0 |
| 0x12 | RECEIVE | handle | — | RAX=0; RDX payload, RSI authenticated sender, RDI sequence |
| 0x13 | REVOKE | handle | RDX target subject | RAX=0 |

Invalid endpoint, zero epoch, invalid/self target and sequence/generation exhaustion return -22. Valid-form stale generation returns -116 before rights check. Missing right or repeated removal returns -13. Full/empty returns -11. Audit exhaustion returns -28 with no policy or FIFO change. Authorized revocation removes the target's grant, advances only the affected endpoint generation, and clears/purges all pending records on that endpoint. Sequence does not reset; subjects retaining rights can OPEN the current generation. The other endpoint is unaffected.

## Protected data layout

Data extent 0x192000 bytes. All R31-E task/CPU regions unchanged. Six new supervisor RW/NX pages in every root:

| Report-relative offset | Size | Contents |
|---|---:|---|
| 0x18c000 | 4096 | PZIPC001: magic, audit count, overflow flag, zeros |
| 0x18d000 | 4096 | Two 0x80-byte policy records: epoch at 0, rights[10] at 8 |
| 0x18e000 | 4096 | Two 0x100-byte FIFO records |
| 0x18f000 | 12288 | 128 96-byte audit entries |

FIFO header qwords 0,8,16,24,32,40: head, count, next sequence, sent, received, purged. Four slots at +0x40, stride 32 bytes; qwords sender, payload, sequence, epoch. Empty slots and padding are zero. Audit qwords: ordinal (one-based), subject, op, operand, input RDX, advisory RSI, result, output RDX, output RSI, output RDI, before epoch, after epoch. Invalid endpoint or zero generation has zero epochs. Count commits last. At capacity the sticky overflow flag sets, further operations refuse, and native readiness refuses.

Native terminal admission requires expected policy, epochs, FIFO counters, zero slots, ordered audit and zero tail, exact task receipts and eight expected hardware faults. The external oracle independently models every traced IPC transaction and compares full policy, FIFO, audit, CPU context and address-space memory, not just readiness.

## Acceptance and scope

Two actual Ring 3 peers exercise authorized FIFO send/receive, full/empty, revoked old and new handles, unrelated endpoint survival; third task tests invalid and unauthorized calls and actual protected-policy read denial (#PF5). Seven other R31-E fault probes remain. Actual unchanged-image capacity negative test checks all 128 recorded transactions from CPU traces, a 129th authorized revoke returning -28 without queue/policy/audit mutation, and native readiness refusal. The resident serial service continues after the normal task cohort retires.

Bounded OS foundation, not general production certification: fixed endpoints and non-recycled task IDs, no dynamic resource creation, blocking IPC, arbitrary buffer copy, persistent audit draining, SMP or physical-hardware qualification. These broader lifecycle features are later work. Linux SDK unchanged. [Research](../research/R31-F.md) · [VM evidence](verification.log) · [OS ledger](../os31/ARCHITECTURE.md).
