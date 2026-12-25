# R23-K-S — native deployment distribution 1.0.0

Single 39,791-byte static native executable dispatches ten frozen KQ/KR operations through sealed same-PID execution and provides six local native version/report/guard operations. The separately versioned outer archive contains the unchanged KP target archive, native tool, documentation and capability/provenance manifest.

[Distribution](dist/) · [Usage](KIT-README.md) · [ABI](ABI.md) · [Report](../research/R23-K-S.md) · [Tests](run/cases.csv).

Verify/reproduce: `./r23ks/verify.sh`. Clean-room test requires permitted user and private PID/mount namespaces with chroot for isolated lab acceptance. Deployment and installed-kit verification pass with no shared libraries, procfs or source tree. Downstream signed lifecycle uses inherited R23-E loader/libc/libsodium and R23-B procfs; separate provisioning required, not bundled. Production signing and physical validation remain open.
