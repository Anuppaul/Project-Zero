# Owner boundary

The new direct-machine-code guard is an experimental fixed-authority
candidate, not part of the frozen release. Verify exact binary hash before
execution. The normal runtime needs only Linux kernel facilities and the
embedded existing native dispatcher with its existing target authority.
External test-only inherited-ceiling setup uses prlimit; no external
prlimit dependency exists in the guard normal path.

Production integration, target limits, CPU exhaustion and whole-tree
supervision/recovery remain open. A later native supervisor must provide
bounded deadline handling, actual child wait/outcome receipt, and independent
verification without modifying the frozen release. No managed deployment,
CA changes or physical acceptance claimed.
