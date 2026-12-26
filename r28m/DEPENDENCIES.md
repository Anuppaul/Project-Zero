# Dependencies

- Native runtime: unchanged R28-L 25,357 B static literal x86-64 executable, exact R28-K control distribution and unchanged R28-H/R28-J native authoring/transition logic. Native deployment/build/inspect/patch/receive do not require Python.
- Optional trusted host: Python 3 standard library (including Linux memfd/fcntl, descriptor-based execve, subprocess, contextvars) and `mcp==1.29.0` for actual MCP stdio only. CLI does not import MCP. Existing transport.py and requirements.txt exactly match frozen R28-K archive members.
- External tests: Python 3, public lab Ed25519 fixture oracle `cryptography`, actual MCP client, Linux namespace/chroot/seccomp for R28-L regression. R28-H native transition needs host loader/libsodium.so.23/libc.so.6. No runtime libraries shipped.
- Test environment emits an existing pydantic_settings incomplete lifespan annotation warning during MCP use; actual session tests pass. No trusted dependency lock/inventory audit, vulnerability certification, hosted-provider or desktop accessibility acceptance is claimed.
