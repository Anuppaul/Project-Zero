# Dependencies · R28-L

- Native dispatcher: Linux x86-64 syscall ABI; nonblocking flock, directory descriptors, getdents64, fstatat/pread, close_range, execveat, memfd_create including Linux MFD_EXEC and MFD_NOEXEC_SEAL, six seals, private writable stack. No PT_INTERP, DT_NEEDED, libc or Python.
- Exact R28-K control archive (478,431 B), verified digest-pinned bootstrap. Five delegated executables retain their original dependency contracts. R28-H dynamic transition requires OS loader, libsodium.so.23 and libc.so.6; no bundled copies in R28-L. R28-J author is native.
- External layout/testing: Python 3, R24-A literal byte layout, exact R28-K catalog and native SHA-256 body sourced from pinned SDK, external R28-H public lab oracle (cryptography), Linux namespace/chroot/locking/seccomp support. Existing pinned artifacts in SOURCE-SHA256SUMS are unchanged.
- Optional Python CLI/MCP from R28-K is not executed by R28-L; no dependency certification or new production trust provisioning is asserted.
