# OS31-A deterministic record-work scheduler v1

The first bounded OS scheduling primitive is an original **record queue**, not
a Linux process/thread run queue. The 923-byte position-independent x86-64
machine-code callable has no imports, syscall, firmware dependency, executable
memory allocator, interrupt handlers or external runtime. It accepts a
caller-supplied bounded state object and returns a record for a dispatcher.
No worker execution, job stack switching or time slicing occurs in this
callable.

## Wire/state format

Exactly **1,056 bytes**, little endian. The 32-byte header is followed by 32
slots of 32 bytes each. This v1 does not allocate memory.

| Header offset | Width | Meaning |
|---|---:|---|
| 0 | 8 | ASCII `PZOSQ001` |
| 8 | 4 | Capacity, exactly 32 |
| 12 | 4 | Active count, 0..32 |
| 16 | 8 | Next sequence, nonzero (initially 1) |
| 24 | 8 | Reserved, zero |

The active prefix of slots is stored in **strictly ascending sequence**;
unused slots are all zero.

| Slot offset | Width | Meaning |
|---|---:|---|
| 0 | 8 | Nonzero work ID, unique in active records |
| 8 | 8 | Earliest eligible logical tick |
| 16 | 4 | Priority 0..7; smaller is higher |
| 20 | 4 | Reserved, zero |
| 24 | 8 | Strictly increasing sequence, nonzero and less than next sequence |

## Call interface

System V internal AMD64 ABI, suitable for direct calls inside future OS code
(or an EFI payload with a deliberate ABI adaptation). No Windows/EFI calling
convention is implied. The six integer arguments are RDI, RSI, RDX, RCX, R8,
R9 respectively. RAX is a signed 64-bit status; callee-saved registers are
preserved. Entry uses 48 bytes of save stack beyond the return address.

`schedule(state, state_bytes, op, arg, arg_bytes, output)`

State extent must be exactly 1056. All described pointers are caller-provided
stable, mapped ranges, with writable state for mutations and writable output
for take. The routine detects null, integer wrap and overlap where applicable;
it **does not** probe arbitrary unmapped or noncanonical memory and cannot
recover hardware faults. The operation's exclusivity and mapping guarantees
are part of its ABI; no concurrent writers or interrupt-driven reentry.

| op | arg | arg_bytes | output | Meaning |
|---:|---|---:|---|---|
| 0 | 0 | 0 | 0 | Validate full canonical state; no write |
| 1 | pointer to exact immutable first 24 bytes of a slot | 24 | 0 | Append record; assign sequence and increment next sequence |
| 2 | unsigned 64-bit current logical tick | 0 | pointer to 32-byte output | Take one eligible record |
| 3 | nonzero work ID scalar | 0 | 0 | Cancel matching record |

Enqueue reserves sequence UINT64_MAX as an exhaustion sentinel: a queue whose
next sequence has reached UINT64_MAX refuses further enqueue (no wrap). IDs
can be reused after removal; an ID is not an authority capability or a global
unique generation token. External authorization and ownership are explicitly
the dispatcher's responsibility.

Selection considers only records with ready tick <= requested logical tick,
ordered by smallest priority, then earliest ready tick, then earliest sequence.
This makes ties stable FIFO. Removal compacts the active prefix and clears
the last occupied slot. A cancellation is not a worker kill; it only removes
a pending record. The caller supplies its own tick source; a decreasing tick
does not rewrite or rebase the queue.

Every operation fully checks the canonical state prior to mutation, including
unique active IDs, strictly ascending valid sequences and zero inactive
bytes. Invalid op/argument shapes, aliasing, state mutations, absent eligible
work and overflow are refused without modifying the state/output. The state
and output are committed synchronously once validation succeeds; hardware
faults or concurrent observation are outside this atomicity guarantee.

| Status | Meaning |
|---:|---|
| 0 | Success |
| -22 | Malformed state or arguments |
| -17 | Duplicate active work ID |
| -28 | Queue full |
| -2 | No eligible record, or requested cancel ID absent |
| -75 | Sequence exhaustion |

IDs and ticks are unsigned, including full 64-bit values. Priority-first
ordering does not guarantee fairness or starvation freedom: preemptive
dispatch, execution budgets, interrupts, timer and work isolation are later
system milestones. The no-syscall callable is not a standalone OS or a
verified VM scheduler.

## Reproduction

`python3 -B os31-schedule/build.py` creates the raw native bytes with literal
opcode hex and rel32 layout fixups. No compiler, assembler, or Git CLI is
used. A disassembly is an external read-only inspection only.

`python3 -B os31-schedule/test_schedule.py` directly maps those raw machine
bytes RX and calls them on real x86-64 hardware in the external Linux test
harness. Its independent deterministic Python reference computes expected
state/output, not native execution. 25,000 seeded calls plus explicit
capacity/sequence/ordering tests passed, including unsigned maximum tick,
stable FIFO ties, duplicate and missing decisions. 3,924 malformed/alias and
bounds refusals passed with state and output unchanged. Exact state/argument
and output spans end immediately before guard pages and validation was tested
against read-only state. Timing includes external ctypes call overhead and
full-state validation, not kernel scheduling latency. See `test.log` for the
measurements and raw SHA256; real firmware/VM boot is separate acceptance.
