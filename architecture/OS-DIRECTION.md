# Project Zero OS: independent binary-first research direction

User direction (23 December 2026): do not require a Linux-like kernel,
Windows-like architecture, or macOS-like system. Existing operating-system
structures are reference points, not implementation templates. The objective
is the best architecture for directly authored executable binary components.

## Candidate design space (not a frozen architecture)

Explore a record-native execution substrate in which versioned executable
components and typed data records are first-class objects. Explicit,
bounded binary contracts describe inputs, outputs, state, and resource
authority. A host-independent byte interface can target different execution
environments; the Linux ABI is only today's verification adapter.

Potential design experiments:

1. **Record objects:** bounded, versioned binary records, explicit validation,
   reproducible identity and eventually durable publication.
2. **Execution capsules:** reviewed native functions plus ABI metadata and
   declared memory, I/O and service requirements.
3. **Authority and isolation:** least-authority grants enforced by actual
   hardware memory/privilege protection; untrusted machine bytes must not
   execute arbitrary privileged operations.
4. **Work scheduling:** investigate event/graph scheduling and bounded
   asynchronous work, rather than presupposing Unix processes or threads
   as the public abstraction.
5. **Device and persistence services:** explicit binary service contracts
   with failure recovery, not a predetermined POSIX syscall or filesystem
   interface.
6. **Compatibility:** optional adapters where justified; the native
   architecture and its applications do not require ELF/POSIX compatibility
   at the public boundary.

The future supervisor, protection boundaries, work model and storage system
are open research questions. Bare-metal hardware still needs initialization,
interrupt handling, memory protection, resource arbitration and recovery,
whether or not those facilities are organized as a conventional kernel.
Compare alternatives and prior art before claiming any architectural novelty.
R21's PZRF format is only a host-tested framing primitive, not an OS storage
engine, executable trust format, cryptographic identity, or isolation system.
Do not start live disk or boot changes; after framework release gates,
boot experiments must run in isolated disposable virtual machines first.
