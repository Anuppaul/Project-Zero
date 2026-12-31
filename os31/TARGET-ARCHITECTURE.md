# Project Zero OS target architecture

Adopted 2026-12-31. Baseline [3473931](https://github.com/Anuppaul/Project-Zero/commit/34739316ffab7f4fa39e659482889c0f82938a2b). This document records the design direction and release criteria. See the [implementation ledger](ARCHITECTURE.md) and [R31-O-B evidence](../research/R31-O-B.md) for measured results. Keep this document in version control as the design evolves. Record superseding decisions with their reason, migration and test evidence.

## Baseline at adoption

The existing record-native resident takes control after UEFI ExitBootServices. The bounded Q35 VM boots two signed resident variants with native SDK checks. Earlier tests cover single-CPU integer contexts, ten isolated test tasks, a limited PZFS volume, fixed-peer ARP/IPv4/UDP, standard VGA at 640×480, two built-in windows and keyboard input. The three preauthorized 192-byte packages have up to 160 bytes of code each. The boot batch finishes and its private slots are reclaimed before GUI startup. Applications still need persistent execution and independent windows.

The original ledger has 11 of 12 gates accepted within their profiles. This fraction only counts those gates. It measures neither production readiness nor the work remaining through R43. The last gate includes security and physical qualification. Document QEMU, host CPU, emulator and physical evidence separately.

## Native boundary and ownership

Author resident code, drivers, services, SDK runtime, applications, recovery and eventual development tools as direct x86-64 instruction bytes. Preserve explicit byte layout, relocation and record contracts. No compiler, assembler, language VM or dependency on a host kernel in the delivered system. Python is currently confined to external layout, fixtures, orchestration and independent verification. External signing and VM tools stay outside the OS. Keep Linux-hosted SDK compatibility work separate. The native desktop requires no Xorg, Wayland, GTK, Qt, Pango or host C runtime. Hardware protocols, firmware, microcode and required vendor firmware remain explicit platform dependencies.

    Ring 3  Editor, terminal, media and browser applications
            DBES freestanding SDK, UI toolkit and client record adapters
            Shell, launcher, taskbar, file manager, search and notifications
            Isolated compositor, fonts, input, storage, network, audio,
            device workers and a recovery supervisor
                    | authenticated IPC and controlled mappings |
    Ring 0  Physical frames, address spaces, CPU dispatch, IRQs, faults,
            capability checks, IPC, device grants and emergency recovery
                    | bounded platform and hardware access |
            CPU, RAM, timers, PCI, displays, GPU, NVMe, USB, NIC and IOMMU

Keep the privileged core small. Retain the existing supervisor mechanisms while moving one service at a time behind the same record interface. Validate each move against the previous implementation. The core owns scheduling, time accounting, interrupt acknowledgement, address-space changes, resource ownership and revocation. Ordinary service restart policy belongs in an isolated supervisor. Retain a minimal independent emergency console. Driver access is limited to granted registers, interrupts and buffers. Require working DMA isolation before granting an isolated bus-mastering driver direct DMA access. Otherwise keep DMA under trusted control or disable the device.

## Execution and communication

**R40 implementation decision** — [Application lifecycle evidence](../research/R40.md). Keep package selection and confirmation in the pinned desktop manager. Let the resident read bounded distribution slots, verify signed publisher namespaces and bind confirmation to the bytes, source and catalog generation. Use the existing single writer and TPM-backed v6 banks for policy, titles, executable digests and version floors. Verify again at launch. Retire withdrawn identities before dispatch and preserve unrelated clients. Keep the [independent publisher](../os40/independent40.py) and [power interruption](../os40/crash40.py) checks for later distribution transports.

**R34 implementation decision** — [Migration and register evidence](../research/R34.md). Recompute application ownership when the live mask changes, after every CPU has left its user root. Count pinned services in CPU load. Preserve the private root and saved register bank for a migrating identity. Clear the bank upon retirement and require a clean first entry on reuse. The tested context includes integer state, x87, MXCSR and XMM0–15. Keep OSXSAVE disabled. Retain the remote root checks and acknowledgement barrier before resuming dispatch.

**R33-G implementation decision** — [Native SMP evidence](../research/R33-G.md). Bring the R34 multicore VM work forward while preserving v6 media and the existing capability ABI. Use one owner CPU per slot, CPU-local round-robin selection, per-CPU interrupt stacks and a FIFO ticket for shared service mutations. Quiesce all application CPUs before retirement, then require CR3 reload and remote root checks before the next dispatch. This favors verifiable lifetime rules at the cost of a barrier each round. The tested profile covers 1, 2, 4 and 8 xAPIC vCPUs. Preserve these tests for later scheduling, topology and hardware changes.

- Derive caller identity from the running task and address space. Enforce subject, object, operation, bounds, lifetime and generation on each request. Reject stale handles after close, crash, revocation or slot reuse. Prevent generation wrap from reviving authority.
- Use versioned records with explicit lengths and bounded queues. Validate sizes and offsets before access. Copy small messages or grant bounded pages with explicit read/write ownership and completion. Never treat application pointers or claimed identities as authority. Define backpressure, cancellation and timeout behavior.
- Join resident events and CPU dispatch through authenticated wakeups. Add blocking waits, preemption, per-service CPU and memory budgets, fair ready queues and a tested idle path. Separate runnable, waiting, faulted and retiring tasks. Revoke mappings before page reuse and scrub private state. Add complete CPU context handling before allowing additional register sets.
- Admit versioned signed application packages from PZFS. Validate package identity, version, executable ranges and requested rights. Map immutable RX code and private RW/NX data with guard pages. Support launch after boot, multiple instances, wait, close, restart and clean reclamation. Preserve the earlier diagnostic batch as regression fixtures.
- Isolate faults. Stop new requests, cancel outstanding work, quiesce hardware, revoke grants, reclaim resources, advance generations and restart with bounded retries. Never silently repeat an operation whose commit result is uncertain.

## Desktop and graphics

**R37 implementation decision** — [Desktop session evidence](../research/R37.md). Pin the Ring 3 shell separately from the compositor. Give it launch, retirement and desktop permissions. Keep identity, keyboard capture, window generations, notification attribution and PZFS commits under resident authority. Supply the shell with filtered catalog and task records. Publish one immutable 32-record plane over the window scene. Reserve both boot files, keep user data on the transactional drive and keep drafts and notifications local to the current session. Retain the [keyboard and pixel checks](../os37/README.md) when R38 adds pointer and device input.

**R36 implementation decision** — [Native GUI SDK evidence](../research/R36.md). Keep application text, selection and animation state private. Submit bounded, pointer-free controls through the R35 endpoint. Validate extended-grapheme endpoints before retention. Give only the pinned compositor the shared SDK text pages, immutable control snapshot and guarded rendering workspace. Keep the [two signed consumers and full-frame oracle](../os36/README.md) for future desktop regressions. The keyboard profile limits each control to 84 UTF-8 bytes.

**R35 implementation decision** — [Native scene and recovery evidence](../research/R35.md). Keep the keyboard queue, focus changes, surface authority and final display copy in trusted code. Give the pinned Ring 3 compositor a read-only snapshot and a writable CPU buffer. Grant client drawing explicitly through v6 permission bit 0x08. Composite retained records in z-order within the dirty bounds. Preserve applications across restart. After two failed retries, stop delivering input, blank the display and require explicit rearm. Keep the [pixel and fault tests](../os35/README.md) for future graphics backends.

An application owns a private surface and submits bounded visual records through its granted endpoint. The compositor validates the scene, clips to the owned region, tracks focus, z-order, occlusion and damage, then presents a complete frame. An app changing one progress bar should submit one change. Repaint all affected regions including shadows and exposed areas. Compare incremental output against a full-render reference. Use immutable submitted frames or explicit buffer handoff to prevent mutation during rendering.

Start with a deterministic CPU renderer. Keep it available for recovery when GPU acceleration is unavailable or fails. Add independent windows, pointer capture, keyboard and touch focus, animation, curves, rounded corners, shadows, transparency, blur, gradients, textures, charts, high-DPI scaling and multiple monitors. Restrict input to its recipient. Require explicit permission for clipboard transfer and capture. Preserve application state across a compositor restart where possible.

**R41 implementation decision** — [Display evidence](../research/R41.md). Preserve the compositor’s logical pixels across display changes. Place physical pitch, scaling, device commands, completion and reset under the resident’s existing dispatch ticket. Give applications only the bounded scene interface. Let the pinned launcher request scale, backend policy and recovery. A failed engine must leave a usable software path when scanout remains available. Future drivers must repeat the [pixel and device checks](../os41/check41.py) and [recovery exercise](../os41/recovery41.py). Evaluate latency separately for each backend and device.

Keep English and Bengali as the initial text scope. Move shaping, glyph data, font validation, rasterization, editing geometry, wrapping, scrolling and text input behind native interfaces. Share validated read-only assets. In the measured 1,140,224-byte Q35 resident image, five text records (133, 177, 290, 291, 292) occupy 1,030,533 bytes including code and data. Measure resident and total storage, peak RAM, cold start and frame time after splitting them. Moving bytes alone establishes no saving.

## Storage, devices and network

**R39 implementation decision** — [Connectivity evidence](../research/R39.md). Keep device ownership, routing, name resolution, DTLS and record sequences inside the resident. Require both a signed entitlement and a revocable foreground grant bound to the actual task generation. Copy bounded messages across the authority boundary. Only retry operations explicitly designated idempotent after application transmission. Drop all live grants at owner retirement. Preserve local editing through loss and reset. Keep the [two network profiles](../os39/README.md) as regression cases for later network services.

**R38 implementation decision** — [Device and integrity evidence](../research/R38.md). Keep PCI discovery, bus-master descriptors, fixed DMA buffers and MMIO in the trusted domain. Poll devices at a joined BSP boundary. Give the shell a small set of authenticated operations and route HID events through established focus ownership. Preserve PS/2 fallback and the transactional IDE volume. Admit a separate NVMe draft record only on explicitly marked lab media. Require full sample, disk and display comparisons plus detach and reset checks for replacement drivers. Keep direct user DMA disabled pending hardware isolation.

**R33-F implementation decision** — [Dynamic memory evidence](../research/R33-F.md). Keep slot identity in supervisor records. Resolve each runtime CR3 from its current arena lease and authenticate it on dispatch and service entry. Allocate the private page tables, stack, data, constants and rounded code extent from the physical frame allocator. Permit heap resize only for the authenticated holder. Teardown revokes reachability before clearing and releasing pages. The bounded single-CPU implementation admits 14 runtime identities, each with up to 16 executable pages and seven heap pages. R33-G adds cross-CPU lifetime and invalidation for the bounded VM profile.

**R33-E implementation decision** — [Execution and crash evidence](../research/R33-E.md). The native scheduler raises and lowers its live upper bound across two pinned services and six runtime slots. Each application has four RX pages and separate RO/NX and RW/NX mappings. A TPM 2.0 NV extend index binds the previous digest and the full catalog including package hashes. Verify the inactive bank on disk, extend once, read back, then publish. On mount choose only the digest-matched bank. Keep registry admission closed on missing or inconsistent trust state. The single-CPU VM uses an independently provisioned disposable swtpm. Deployment enrollment, hardware validation and release-chain trust remain separate gates.

**R33-D implementation decision** — [Dynamic catalog and trust evidence](../research/R33-D.md). PZFS root descriptors name read-only source extents. The resident allocates up to 32 identity rows and maps two RX pages, RO/NX constants and private RW/NX data per runtime application. The root-signed key policy and catalog share ordered publication. Revocation retires affected apps before the next slice. R33-C banks remain separate and v4 requires signed re-import. Independent TPM freshness and larger resource pools remain open.

**R33-C implementation decision:** preserve the original small PZFS records and use a separately bounded dual-bank application registry (signed canonical body, seal, ordered flush and per-identity retained version floor). The two runtime identities now execute independently from immutable pages up to 4 KiB. See [measured evidence](../research/R33-C.md); extensible storage allocation, arbitrary native package source, multi-segment loader and independent anti-replay anchor are future gates.

Extend PZFS with bounded file handles, atomic publication, durable flush ordering, recovery, quotas and concurrent access. Preserve prior valid snapshots. Expose selected files to applications through revocable rights. Add NVMe and USB support, keyboard, mouse and audio playback, recording and mixing. Keep service APIs independent of individual controllers. Add network configuration, routing, transport, name resolution and authenticated secure channels behind per-application network rights. Verify disconnected operation, reset and recovery without losing unrelated work.

## Trust and release

Default deny. The editor starts with its own surface and explicitly selected files. The media player can additionally request playback. A browser needs a network grant. Microphone, camera, clipboard, capture and broader file access require separate grants. No ordinary application receives raw device access or another app's private memory.

Authenticate the manager, release, policy and executable package separately. Keep production private keys outside the repository. Treat the firmware root, policy keys, TPM provisioning, rotation and revocation as distinct lifecycle operations. Pin the intended platform and counter identity and establish an authenticated baseline. A missing, cleared, replaced or inconsistent counter must never cause silent re-enrollment.

For R31-O, validate signed policy slots and the independent counter. Keep the current policy while staging the authorized successor in the alternate slot. Flush and verify it before requesting one counter advance. Read back the counter before publishing new authority. After interruption, re-read both sources and choose the exact committed epoch. An uncertain increment must never trigger a blind retry. Refuse mismatches, stale snapshots and unauthorized rollback. Track release rollback separately from policy freshness. Replaying a disk within a policy epoch needs its own release-generation protection. Test power loss at each boundary, malformed records, revoked keys, missing TPM and restored old media. Distinguish disk-only rollback from rollback of both disk and virtual TPM state. Require a trust anchor outside the rollback domain for the latter.

**R42 implementation decision** — [Self-hosting evidence](../research/R42.md). Keep the build service at a joined supervisor boundary. Give the pinned manager an identity-based selection and an explicit install command. Keep executable placement records immutable, generated pages private and non-executable, and the OS anchor independent of application publication. Require the installed image to carry the builder and actually produce another bootable generation. Recheck the active image, catalog and preview before installation. Preserve the committed bank through flush, full comparison and TPM publication. The VM assumes a trusted selector and separately provisioned TPM. Production migration needs an authenticated selector and an independently recoverable trust root.

**R43 implementation decision** — [Recovery evidence and open gates](../research/R43.md). Give a second physical role to a paired copy of the OS record. Commit once after comparing both inactive banks. Keep the recovery selector outside the resident and allow it to repair only the exact committed bank on the identified primary. Preserve the archive, application catalog and trust state during recovery. Separate the self-hosting lab from the signed release profile. In the latter, require firmware trust, the signed selector's release digest and the existing TPM state to agree. Retain independently bootable recovery media. Require physical power cuts and long-duration measurements on each supported hardware profile before release.

**R43-B implementation decision** — [vTPM evidence](../research/R43-B.md). Keep the TPM emulator control socket private to the lab processes. Require QMP to confirm the selected device and accelerator. On the signed policy path, admit only the provisioned TPM 2.0 counter definition and its expected Name. Read back after every confirmed change and use a fresh read after any interruption. An index Name binds public attributes. A deployment must establish platform identity separately and keep an independent trust anchor outside a restorable VM snapshot.

**R43-C implementation decision** — [Boot timeout evidence](../research/R43-C.md). Use elapsed device time for storage waits. Retain a bounded refusal for a stopped clock and stop immediately on a reported device error. Keep diagnostic state in supervisor memory. Require tests for delayed completion, rollover, timeout and loss of power during the flush on each drive. Use fresh PC fixtures to pick up the new resident page. Existing TPM-bound media keep their installed image.

## Delivery sequence and acceptance

| Stage | Deliverable | Evidence required before acceptance |
| --- | --- | --- |
| R31-O | TPM 2.0, authenticated counter binding and anti-replay | Enrolled VM, actual guest counter persistence, replay rejection, interruption recovery and signed resident regression |
| R32 | Minimal privileged core and isolated services | First restartable service, denied stale grants, exact cleanup and continued unrelated work |
| R33 | Dynamic applications and executable lifecycle | Launch after boot, concurrent apps, fault, restart and exact reclamation |
| R34 | Multicore execution and dynamic memory | Multi-vCPU scheduling, context preservation, concurrent map/unmap, cross-core invalidation and stress |
| R35 | Native compositor | App-owned windows, focus isolation, damage correctness, restart and CPU fallback |
| R36 | Advanced DBES native GUI SDK | Two consuming apps, reusable controls, English/Bengali editing and rendering regression |
| R37 | Working desktop | Launcher, shell, taskbar, file manager, search and notifications in one persistent session |
| R38 | Hardware drivers | USB, keyboard, pointer, audio, NVMe, detach/reset, DMA ownership and data integrity |
| R39 | Network and secure connectivity | Permission denial, configuration, real peer interoperability, secure sessions and network loss recovery |
| R40 | Application ecosystem | Install, verify, run, update, revoke and uninstall independently distributed native apps |
| R41 | GPU acceleration | Measured frame latency, isolation, reset, display scaling and software fallback |
| R42 | Self-hosted DBES | Build, verify, install and boot a successor on Project Zero without a host OS, Python, compiler or assembler in the build path |
| R43 | Physical qualification | Documented hardware matrix, extended soak, power loss, performance, security review and release recovery |

Dependencies may be prototyped earlier. Record deviations explicitly. Keep the original release and a recovery path available. Publish reproducible inputs, hashes, VM profiles, negative tests and measured regressions. A successful component test alone cannot close an integration gate.
