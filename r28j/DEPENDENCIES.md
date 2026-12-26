# Runtime dependencies

Linux x86-64; direct DT_NEEDED libsodium.so.23 (lab 1.0.18);
trusted ld-linux-x86-64.so.2 and transitive libc. flock on the
local filesystem, close_range CLOEXEC, dup3, sealed executable
memfd, execveat, FD limit >=203 and fd-based filesystem access.
No compiler, assembler or Python required in native operation.
No changed Core/SDK tools. ELF only carries public test root.

Optional host uses Python 3.12 stdlib and MCP 1.29.0 for the
stdio server. Python transport and optional host framing,
transaction orchestration and exclusive output publication do
not generate native instructions. External verification uses
Python 3.12, cryptography, actual Linux pipe FIONREAD/flock
and user namespace/chroot. Tests use no procfs introspection
or ptrace for operation-lifetime observations. Isolated library
copies are disposable and not redistributed. No dependency
security/legal/production attestation.
