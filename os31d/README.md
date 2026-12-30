# R31-D — descriptor, interrupt and hardware-tick plane

**OS-04 profile:** x86-64 single bootstrap CPU, UEFI/OVMF, QEMU q35 (TCG), legacy dual 8259 PIC and 8254 PIT; i440FX/IDE compatibility boot. The resident is literal x86-64 machine code. Python only places bytes, applies explicit relocations, packages EFI and FAT/GPT disk, and independently verifies native execution. No compiler, assembler, Git CLI, Python runtime, Linux kernel, or firmware service is used by the resident after ExitBootServices.

## Run and verify

Use an isolated disposable VM (no host disk passthrough). From this directory decompress `project-zero-r31d.img.gz`, copy a fresh writable OVMF VARS file, and boot (paths depend on distribution):

```sh
gzip -dk project-zero-r31d.img.gz
cp /usr/share/OVMF/OVMF_VARS_4M.fd vars.fd
qemu-system-x86_64 -machine q35,accel=tcg -cpu qemu64,+nx -m 256 \
  -nodefaults -display none -nic none -no-reboot -serial stdio \
  -drive if=pflash,format=raw,unit=0,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,unit=1,file=vars.fd \
  -drive if=none,format=raw,id=esp,snapshot=on,file=project-zero-r31d.img \
  -device virtio-blk-pci,drive=esp,bootindex=1
```

From repository root: `sh os31d/verify.sh` runs previous OS milestones, deterministic media rebuild, independent host descriptor and firmware refusal tests, actual VM and injected-fault tests, plus timer/controller tests. Set `QEMU`, `OVMF_CODE`, `OVMF_VARS`, and if required `QEMU_DATA` to installed paths. Assertions must be enabled. From this directory `sha256sum -c SHA256SUMS` checks artifacts. Debug and qtest channels are private local FIFOs for disposable VMs.

## Native contracts

R31-C private paging, arena and authority/event record semantics are retained; the R31-C image rebuild remains byte-identical. R31-D data extent 0x14a000 at report base (R15 during resident control flow).

| Offset from report | Region |
|---|---|
| 0x131000 | GDT and GDTR/IDTR pseudodescriptors, sealed RO/NX after LTR |
| 0x132000 | Complete 256-entry IDT, sealed RO/NX |
| 0x133000 | 104-byte TSS, RW/NX, I/O bitmap beyond descriptor limit |
| 0x134000 | Exception state; five 72-byte records at +0x200 |
| 0x134100 | Timer and interrupt diagnostics |
| 0x135000 / 0x13a000 / 0x13f000 / 0x144000 / 0x149000 | Unmapped guards |
| 0x136000..0x139fff | RSP0 (privilege stack reserved) |
| 0x13b000..0x13efff | IST1 controlled and unexpected exceptions |
| 0x140000..0x143fff | IST2 double fault |
| 0x145000..0x148fff | IST3 NMI |

All stacks supervisor RW/NX. Code selector 8, data selector 16, TSS selector 24. All gates DPL0, present interrupt gates; no user ABI yet. Vectors 0–31 have distinct frame-normalizing stubs, 32–47 distinct IRQ stubs, 48–255 share fail-stop unexpected-vector target. IRQs use current resident stack. GDT/IDT sealed only after selector/TR load; INVLPG flushes permissions.

`exception_probe` permits precisely armed DE/BP/UD/GP/PF frames only; verifies saved RIP/error/old RSP/CS/SS/flags, exact IST1 stack location and CR2 on PF. Disarms before IRETQ. Unarmed or unexpected events fail stop, recording vector/error/CR2/RIP/stack/selectors/RFLAGS. NMI uses IST3, independent diagnostics and IRETQ; double fault uses IST2 and halts. Non-PF CR2 is prior architectural CR2, not a fault address. No arbitrary recovery or isolation claim.

`timer_init` (one shot, IF clear) masks both PICs, checks CPUID/MSR, disables active xAPIC and refuses active x2APIC; remaps PIC bases 0x20/0x28, programs PIT channel 0 mode 2 divisor 11932; unmasks only IRQ0. `timer_probe` waits for eight actual IRQ0 via STI/HLT/CLI and validates counters and exact rational time. On success IF is enabled for resident work. IRQ stubs preserve touched GPRs and return through IRETQ. Unexpected actual IRQs are masked with proper master/slave EOI; spurious 7 gets no EOI, spurious 15 master-only EOI. `timer_read_ns` and `timer_read_ticks` return one aligned 64-bit counter in RAX; `timer_disable` masks both PICs, clears IF and is terminal for the clock (no restart).

Timer diagnostics at report+0x134100: magic PZTMR001 then 16 qwords: ticks, cycles, ns, rational remainder, IRQ0 count, unexpected IRQ count, spurious7, spurious15, master EOI, slave EOI, original and resultant APIC_BASE, flags, probe start/end, unexpected IRQ mask. Flags: init=1, APIC checked/disabled=2, probe passed=4, disabled=8, fatal=128. Clock is exact integer rational accounting of **delivered** ticks at nominal 1,193,182 Hz, not calibrated wall-clock time or compensation for lost/coalesced IRQs.

## Limits

Bounded VM acceptance of OS-04, not physical hardware qualification, SMP, APIC/IOAPIC, ring 3, task switching, device-service isolation, real-time guarantees, or production OS completion. RSP0 is constructed and verified but privilege transitions belong to OS-05. The short descriptor replacement transition remains fail-stop if a fault arrives; NMI during the transition was not independently injected. Real spurious IRQ15 and real IRQ7/15 were device-injected; true master spurious IRQ7 arbitration is not claimed (software INT tests the exact absent-ISR branch in a disposable VM). Legacy PIC/PIT is an explicit initial platform design. The readiness probe requires IRQ delivery; missing IRQs prevent ready and are caught by the external VM timeout (no calibrated boot watchdog yet). See [research](../research/R31-D.md), [test log](verification.log), and [ledger](../os31/ARCHITECTURE.md).
