# R26-F — bounded application resource/lifecycle SDK acceptance

Parent e0fc26521bd1c97d22f0019d98fa2daa9181d393 (R26-E).
Extend the exact 15-entry catalog with anonymous memory ownership,
CLOEXEC descriptor ownership, release and pure lifecycle transition.
Independent text-summary uses all five new primitives plus exact existing
read_some, write_all and strict UTF-8 scalar counter. Keep old components,
selector, inspector and release candidates unchanged. No compiler or
assembler. Validate actual kernel allocation and release, descriptor reuse,
nonzero/invalid inputs, ownership-aware lifecycle transitions, actual
failure-path denial, partial initialization, interruption/restart and
independent end-to-end binary outputs. Freeze exact catalog, receipts,
fixtures and replay. This is bounded resource ownership, not general
process scheduling/OS or production acceptance.
