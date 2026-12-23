# R21-C2: static native layout and latency optimization
Keep R21-C disk format, bounds, status, lock, validation, snapshot and fsync
barriers identical. Freeze original R21-C binaries and C -O3 -march=native
comparison. Remove dynamic interpreter startup by packing syscall-only bytes
into static ELF. Unroll CRC32C dependency loop by seven, remove two dead
register moves. Build only from literal existing/new machine bytes;
Python resolves relative labels and packs ELF metadata, never encodes an
instruction from mnemonics. Target the four previous losing cells without
discarding any others. Matched C, old native and new native, balanced order.
Power-cut VM requires QEMU, kernel, static BusyBox and mkfs.ext4; probe
existing tools and authorized package route. If blocked, preserve exact
reason and provide repeatable setup instructions. Never substitute a
process kill for VM or electrical cut. Preserve R21-C and R22-A.
