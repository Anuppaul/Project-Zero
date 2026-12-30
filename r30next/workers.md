# R30-M · Bounded Linux x86-64 concurrency

Four reusable SysV AMD64 v1 entries total 590 bytes. All runtime instructions are literal machine bytes. The external Python verifier packs input, calls the entries directly and checks a separately linked [consumer](workers.py). Calls return signed i64. The caller owns valid, stable, writable shared memory and supplies aligned, initially zeroed state.

| ID | Arguments in order | Contract |
|---|---|---|
| 257 | ring pointer, u32 operation, u32 item | Nonblocking multi-producer, multi-consumer FIFO for 16 unsigned words. Operation 0 pushes, 1 pops, 2 seals and 3 cancels. Pop returns the full u32 domain. Other successful calls return zero. |
| 258 | trusted native callback address, shared context pointer, u32 index 0–15 | Forks one worker. Parent receives a positive PID. Child invokes the callback with context and index and exits with the low byte of its return value. |
| 259 | positive child PID, u32 mode | Wait for that exact child in mode 0 or poll in mode 1. Returns Linux wait status, -11 while pending, or negative errno. Retries interrupted wait. |
| 260 | aligned u32 generation pointer, u32 operation, u32 expected | Operation 0 waits only if the generation is unchanged, with a two-second futex timeout. Operation 1 atomically increments and wakes all. Recheck the predicate after every wake. Returns zero or negative errno. |

The ring stores lock, head, count and state as four little-endian u32 fields, then 16 slots, for 80 bytes total. State 0 is open. State 1 rejects new pushes with -32 and drains until pop returns -61. State 2 drops queued work and returns -125 on further operations except repeated cancellation. Claimed work stays owned by its worker. Contention returns -16. Full pushes and empty open pops return -11. Invalid arguments or corrupt indices return -22. The caller must retire a ring if a process dies holding its lock.

## Two-worker application

`square-pool` accepts little-endian u32 count 2–256, cancellation flag 0 or 1 and exactly count unsigned words. Two child processes share one anonymous page. Each squares one claimed item and publishes readiness before either can continue. The parent either releases both, feeds the rest and seals, or cancels pending work before release. It joins both exact PIDs. The two-worker barrier demonstrates simultaneous worker lifetimes. Physical CPU placement depends on the host.

Stdout contains two u32 completion counts, two u32 child PIDs and count u64 squares in input order. Cancellation retains exactly the first two squares and leaves all other output slots zero. PIDs and the split of completed tasks may vary. Invalid input exits 1 without emitting results.

Use trusted callbacks in a single-threaded native parent with normal child reaping. Keep the launched set bounded and join every child. The pool uses two workers, a 16-slot queue, bounded retries and cooperative cancellation at the item boundary. Callbacks inherit descriptors and must obey their own work limits. A blocking join has no preemption deadline.

## Reproduce

Run `python3 -B r30next/test_workers.py PATH_TO_FIXTURES` on the built catalog fixtures. Each pass checks 20,000 seeded FIFO transitions, 8,192 exact-once jobs under contention, corruption refusals, shared generation wakeup, nonblocking join and exit status, 64 independent two-process runs including 32 cancellations, and seven invalid streams. The executable is 2,010 bytes. Its SHA-256 is `a4cb170c88ec93b4c95430f9036ef5db5b54d7495eadeef26d20d776595caaec`.
