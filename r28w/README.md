# R28-W — bounded native explicit CSV export sinks

[Research](../research/R28-W.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Export evidence](export.txt)

Inventory Tally v7 is a distinct static Linux x86-64 direct-machine-byte application. Explicit Export accepts writable pipe/FIFO and connected Unix/IPv4/IPv6 stream sockets (only Unix socketpairs and pipes exercised here). It rejects regular files, arbitrary devices, datagrams, read-only descriptors and aliases of the display stream before writing CSV. In descriptor mode, a separate external consumer can redirect accepted pipe output to disk:

    ./v7.elf fd 3<&"$DISPLAY_FD" | cat > inventory.csv

Replace DISPLAY_FD with the number of an already connected authorized display stream; provide the existing cookie input contract. This example is not a display setup utility; the external consumer is responsible for file I/O and durability. The GUI does not acknowledge consumer receipt or durable storage.

Run `./r28w/verify.sh` in an authorized Linux x86-64 lab; `--new-only` skips the full R28-V replay. `--require-local` returns 3 if the independent R28-U actual filesystem gate is blocked. For retained evidence use fresh caller-owned directories:

    python3 -B r28w/test.py ./.r28w-owner-work ./.r28w-owner-evidence

No compiler, assembler, interpreter or library is required by the native ELF. Python is an external literal byte layout and test oracle only. The independent progress ELF is a test fixture, not a runtime service. Frozen releases and earlier GUI images are untouched.
