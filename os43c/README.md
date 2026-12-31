# R43-C · Boot recovery under storage latency

[Results and limits](../research/R43-C.md) · [Native bytes](native43c.py) · [Device page](banks.bin) · [Symbols](components.json) · [Checksums](SHA256SUMS)

Use this directory for a new paired-drive PC development lab. The resident waits for ATA completion against a sampled guest clock, and records the reason for a failed wait in supervisor memory. The Q35 signed rescue profile retains its earlier virtio drive layout. The original R43 lab remains reproducible for comparison.

## Start a disposable desktop

Use the [R43 host prerequisites](../os43/README.md) and [R43-B swtpm configuration](../os43b/README.md). Use Python 3.11 or later with assertions enabled. Run from the repository root on Linux x86-64. The recorded environment uses QEMU TCG, a private TPM 2.0 emulator and OVMF 4M. The storage tests use isolated temporary disk images and local loopback. Keep all state private. Never supply host drives, personal files or production keys.

```sh
set -e
. vm-lab/env
python -B os43b/config43b.py
lab=$(mktemp -d)/zero
python -B os43c/media43c.py prepare "$lab"
python -B os43c/media43c.py advance "$lab"
```

The offline demonstration sends Down, F5 and F6. It checks the rendered preview, boots generation 1 and verifies both copies against the TPM. For interactive operation use `python -B os43c/media43c.py run "$lab"` on a host with a QEMU display backend. Use a fresh directory for R43-C. Reopening older media preserves the guest bytes already installed there. Keep the complete lab together, including firmware variables and TPM state.

## Reproduce the boot investigation

```sh
python -u -B os43c/retry43c.py --profile legacy
python -u -B os43c/retry43c.py --profile fixed
python -u -B os43c/clock43c.py
python -u -B os43c/run43c.py barrier
```

The legacy command requires a failed flush, a premature refusal during a two-second delay and a separate CPU trace with the dirty flush withheld. Only that last diagnostic boot uses a QEMU instruction-address filter. Its range covers the lab's observed 256 MiB firmware placements. A different layout or very slow host may invalidate the reproducer. Missing trace data fails the check.

To repeat the original expectation that the old guest must recover with no injected delay, add `--control` to the legacy command. This extra control can fail under host load. [One such failure](natural.log) is preserved, including the unexpected receipt. The fixed command always requires both the ordinary retry and a clean follow-up boot. [Clock checks](clock43c.py) deliberately provision two separate fault variants. Neither variant is in the desktop image.

## Verify recovery and sustained operation

Run the tests sequentially to limit host contention. The cut tests kill their own disposable QEMU processes. The signed tests require the additional OVMF and signing tools described in R43.

```sh
set -e
python -u -B os43c/run43c.py power
python -u -B os43c/inflight43c.py
python -u -B os43c/run43c.py cache
python -u -B os43c/run43c.py secure-cache
python -u -B os43c/run43c.py signed
python -u -B os43c/run43c.py replay
python -u -B os43c/run43c.py errors
python -u -B os43c/run43c.py generations --cpus 2
python -u -B os43c/run43c.py generations --cpus 4
python -u -B os43c/run43c.py soak --cpus 1 --seconds 90
python -u -B os43c/run43c.py soak --cpus 2 --seconds 900 --interrupt-log
```

Omitting the duration requests 86,400 real seconds plus setup and final checks. By default the soak suppresses the verbose QEMU interrupt file. Keep that trace only on shorter runs with enough temporary storage. The workload records every edit, checks app isolation, restarts the compositor, changes display scale and verifies both NV indices after shutdown. A partial log cannot qualify a duration. Keep the workload running through its final PASS and require exit code zero.

```sh
python -u -B os43c/run43c.py soak --cpus 2 > endurance.log 2>&1
```

## Verify the archived run

```sh
(cd os43c && sha256sum -c SHA256SUMS)
python -B os43c/verify43c.py
```

The verifier reconstructs the public 4 KiB driver page, checks all relative references, decodes boot and timing records, recomputes the published generation chains and checks the saved workload sequence. It expects the archived negative control and rejects unexpected tracebacks. The page carries a public identifier and is a linked component of the OS. Provision fresh disposable media for a runnable image. The Python tools perform byte layout, test setup, device emulation and external verification. All guest driver logic is literal x86-64 machine code.
