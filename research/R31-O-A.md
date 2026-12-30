# R31-O-A — authenticated firmware boot VM subgate and TPM groundwork

Base 1e3de42c1dcf03e980d31b2f93cc5addde40dbc2. Scope: bounded Secure Boot VM evidence, **not** full R31-O acceptance.

A literal x86-64 loader checks firmware SecureBoot and SetupMode, authenticates the exact child with the existing native RSA/SHA-256 verifier, then invokes firmware LoadImage/StartImage under OVMF custom-key Secure Boot. Five actual Q35/SMM VM tests passed: positive authenticated chain, invalid native signature refusal, unsigned child firmware refusal, disabled Secure Boot refusal, unsigned outer loader nonexecution. The R31-N release manager derivative applies the same native variable gate before block I/O. Six accepted operations and three refusals on exact signed resident payloads were independently checked against complete 64 MiB target bytes. This is not independent TPM-backed anti-replay.

TPM 2.0 command transport and native response parser: 133 CPU cases. Native bounded epoch predicate: 144 CPU cases. Actual external libtpms engine counter 1 -> 2 -> 2 after permanent-state reload. Actual absent-TPM VM refusal. The environment permits neither an ordinary AF_UNIX socket nor a positive swtpm QEMU connection; no positive TPM VM is certified. The prior legacy pc/PIIX Secure Boot attempt produced no terminal serial receipt; two actual q35 boot probes reached the signed manager selected-version receipt but neither certified original SDK readiness. Prior R31-N crypto and authority CPU regression passed (15 SHA length checks, 69 multiplication cases, RSA rejection cases, 178 authority cases).

External standard Authenticode media signing and disposable enrolled firmware variables are prepared using sbsign and virt-fw-vars; no guest compiler or assembler, no private keys published. Native RSA signs and verifies the exact child and release policy bytes. Firmware trust root is an explicitly provisioned lab key.

Remaining: authenticated TPM provisioning/transport and counter binding; crash-consistent anti-replay and replay-resistant trusted storage; actual resident secure-boot support on qualified hardware profile; production keys and physical hardware/security qualification. OS ledger remains 11/12 complete; R31-O stays open.

[Code, instructions and raw evidence](../os31o/README.md).
