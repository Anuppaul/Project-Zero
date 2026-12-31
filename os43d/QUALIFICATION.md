# R43-D qualification requirements

[Implementation and VM results](../research/R43-D.md) · [Lab setup](README.md) · [Supervisor](qualify43d.py) · [Independent check](check_report43d.py)

## Current decision

| Requirement | Evidence and status |
| --- | --- |
| PC and Q35 under TCG with a private TPM 2.0 emulator | [Observed](tcg.log). The recovery and functional cases are listed in the [study](../research/R43-D.md). |
| KVM on this cloud host | **Blocked**. [Both QEMU launches](kvm.log) failed to initialize KVM. The binary lists KVM but the host exposes neither /dev/kvm nor VMX or SVM. The [default run](blocked.json) exited 2. |
| A continuous 86,400 seconds under KVM | **Open**. A verified short run exercises the harness. An [interrupted cloud attempt](interrupted.log) has no final observation. Durations from separate runs cannot be combined. |
| Physical machines, actual power removal, production release | **Open**. Each needs separate evidence, even after a successful KVM day. |

## One unattended day on a persistent host

Run from a complete repository checkout on a Linux x86-64 host with a working KVM device accessible to the current user. Use a persistent login or service that survives logout, disable automatic sleep for the test and provide space on both the temporary and result volumes. Use the dependencies in [the lab setup](README.md). A live QEMU preflight requires the requested accelerator. A missing KVM device or a guest without a usable vTPM cannot earn KVM credit.

The default supervisor uses two vCPUs and a private disposable PC VM. It requires a **new** output directory. It creates synthetic paired release disks, application media, firmware variables and a fresh software TPM on every run. Setup and final validation are outside the requested interval. Keep the directory name so the result can be checked from another terminal.

```sh
umask 077
out="$HOME/zero-r43d-$(date +%Y%m%d-%H%M%S)"
printf '%s\n' "$out"
nohup python3 -B -u os43d/qualify43d.py "$out" >"$out.console.log" 2>&1 </dev/null &
echo "$!"
```

The command needs no ChatGPT connection, display, operator input or scheduler. On systems that kill user processes at logout, run the same supervisor in a persistent service or keep the login active. A foreground run is also supported.

```sh
cat "$out/progress.json"
tail "$out.console.log"
python3 -B os43d/journal43d.py "$out/run.journal" --progress
```

The progress reader exits 3 for an incomplete stream. A starting VM can take time to produce the first record. A torn last record during a concurrent read requires another read once the write finishes. After termination run the following commands with the same output path.

```sh
cat "$out/report.md"
python3 -B os43d/check_report43d.py "$out"
```

Require supervisor exit 0, independent check exit 0, `COMPLETE_24H`, `kvm_24h_verified=true`, the matching KVM QMP observations and at least 86,400 measured seconds. Save the exact source revision and result directory together. A run explicitly requested with `--accel tcg` can exercise the same duration logic but always leaves the KVM flag false. A shorter request always receives a short label.

## Evidence and rejection criteria

- The VM launches Tally in an isolated slot. Every cycle checks a value change and reversal, the live executable, private data and eight denied management calls. Every tenth cycle starting at cycle one restarts the compositor and switches scale out and back. Only the compositor restarts.
- Host monotonic time measures the continuous window. A single receipt, fixed vCPU thread identities, running state, frame progress, heartbeat and unchanged release write counters are required. QMP events such as stop, reset, suspend, shutdown, watchdog, I/O error or guest panic invalidate the window. A host suspend of one second or more detected through the boot clock also fails verification.
- About every 15 seconds the worker flushes a sequence-numbered, SHA-256 chained JSON record to `run.journal`. It samples process start time, PID, CPU time, RSS, thread count and open descriptors for QEMU, swtpm and the observer, plus free bytes on both volumes. CPU uses one logical processor as 100%. Sampled maxima can miss brief peaks. The chain detects corruption and ordering errors. It provides no protection against a malicious operator who can replace all files.
- The supervisor updates `progress.json` atomically, keeps `worker.log` and terminates a stalled worker after 300 seconds without a new record during provisioning or 120 seconds during measurement and final checks. The verifier rejects sample gaps of 90 seconds or more. A caught interruption produces a failed report. Host loss or SIGKILL can leave only progress files. Never resume or concatenate a broken window.
- After the interval the observer compares the final screen and process mappings, reads both complete OS disks and reads the release and catalog NV indices after QEMU exits. The supervisor independently replays the journal before writing `report.json` and `report.md`. JSON includes the worker exit, emulator and firmware file hashes, Python version, QEMU version, per-process metrics, timing and evidence digests. The standalone checker compares the journal with the report and the QMP log. Keep the evidence private until reviewed.

## Further qualification

Repeat the [storage matrix](README.md) on the KVM host in separate disposable runs. Intentional power cuts cannot occur inside the continuity window. Record CPU, firmware, storage stack, QEMU, swtpm and host configuration with each result.

For physical qualification use dedicated lab machines, expendable matched drives, recoverable firmware and independent rescue media. Validate real controller flush semantics, timed-out device recovery, board-specific clocks, power removal before and after publication, media replacement, hardware TPM persistence and cold recovery across the supported device matrix. Require independent recovery drills and release-key custody review before production approval. The development fixture uses disposable keys and test NV authorization. It is unsuitable for a production trust root.
