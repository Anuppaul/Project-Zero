# R32-B — persistent isolated services and post-ready recovery

This separate candidate follows the saved [native architecture](../os31/TARGET-ARCHITECTURE.md). It retains the literal R31-K native loader, context switch and authenticated dispatcher as baselines, while changing the lifecycle from one boot batch to repeated bounded resident work. No old release or SDK artifact is replaced. Python lays out manually authored x86-64 bytes and orchestrates external testing/signing only.

## Execution contract

- At startup PZFS admits the three exact 192-byte allowlisted packages. No application executes before the resident ready marker. Each admitted slot has a distinct root, private RW/NX data and stack, RX code, two unmapped guard holes, and no writable supervisor alias to code.
- After readiness, the resident poll loop admits one round-robin dispatch per observed PIT tick. A yield, syscall, IRQ or fault returns to the resident kernel context. Each fresh dispatch restores the saved user context rather than relaunching it. The 32-consecutive-timer-interrupt watchdog prevents a non-yielding fixture from monopolizing the CPU. The historical 128-total-call limit is replaced by per-slice accounting; lifetime counters remain bounded 64-bit quantities checked for overflow.
- Authenticated operation 0x23 accepts only the running subject's own object and the current supervisor-held generation while its grant is open. It conveys no raw device access, memory pointer, or arbitrary endpoint authority.
- On terminal state, the resident closes the grant first, selects exactly one slot, validates its paging hierarchy, clears user aliases, invalidates, restores the supervisor-only RW/NX code alias, and scrubs all seven pages. Only that slot's metadata is removed. The supervisor retains fault reason, RIP, heartbeat and terminal state. An eligible fault advances the generation, reloads the exact package from PZFS, seeds its private bootstrap page and schedules it afresh. Completion is retired without retry. Two retries maximum; a third fault quarantines the slot. Missing or altered admission does not activate a service. Other slots are not reset.
- The diagnostic SDK workers keep independent private heartbeat counters, GPR state and stack markers; they also publish English/Bengali UTF-8 and numeric results. The faulting service exercises old-generation denial and new-generation success after restart.

## Reproduce

Run from the repository root with QEMU and OVMF as documented by R31-K. For the enrolled Q35 direct-boot case use the R31-O signing-tool prerequisites (`sbsign`, `virt-fw-vars`) and disposable VM variables. No production keys are involved.

```sh
python os32b/layout.py --output /tmp/pz-r32b
python os32b/vm_check.py --case all
python os32b/vm_check.py --case normal --soak
python os32b/q35_check.py
python os32a/vm_check.py
(cd os32b && sha256sum -c SHA256SUMS)
```

The four unsigned PC variants and the Q35 variant are byte-reproducible; exact native EFI hashes and package hashes are in [rebuild.log](rebuild.log). Actual [seven PC profiles](vm_check.log), [two extended profiles](soak.log), [enrolled signed Q35 direct boot](q35_check.log) and [four R32-A regression profiles](r32a_regression.log) are archived. The signed EFI has a disposable key and is intentionally not reproducible byte-for-byte across signing runs.

Scope: first dedicated restartable service in a single-CPU, three-slot, preauthorized package profile. The native privileged supervisor currently implements the fixed two-retry policy; an independently isolated restart-policy service, general capabilities, persistent application launch API, device/DMA recovery, production trust and signed release-manager/TPM integration remain open. The legacy desktop summary is a boot diagnostic, not a live service manager. No claim that all OS milestones are accepted.
