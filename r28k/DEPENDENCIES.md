# Control-plane runtime and tooling boundaries

Detached bootstrap: static Linux x86-64, 4 KiB pages,
sealed executable memfd, close_range, pidfd/timerfd,
flock, renameat2 no-replace, fsync; 2 MiB stack frame plus
ordinary process stack. No Python, dynamic loader or compiler
for the two new bootstrap executables. Exact frozen payload
deploy/recovery tools are static. Installed R28-H transition and
R28-J leased author manager require trusted
/lib64/ld-linux-x86-64.so.2, libsodium.so.23 and transitive libc,
with Linux close_range CLOEXEC and RLIMIT_NOFILE >=203 for
leased authoring. The exact installed signed authority trusts
only the public test root, not production keys.

Optional author CLI: Python 3.12 standard library;
MCP server: MCP 1.29.0 and its environment dependencies.
User installs optional dependencies separately, not in the
control or payload tree. No bundled host OS libraries or
Python interpreter, no runtime source-code compilation.
The distribution includes both frozen payload archives as
data; individual contained apps may have their own dependencies.
Verify original payload documentation for those.

External package creation, metadata, verification and public
lab records: Python 3.12, cryptography (test records only),
gzip/zlib standard library, Linux user namespace/chroot and
installed lab loader/library copies for isolated tests. These
copies are disposable and not redistributed. No independent
CVE/legal/dependency or production platform attestation.
