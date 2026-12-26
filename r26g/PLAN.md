# R26-G — Integrated SDK lab acceptance

Parent c0d7f9308a58e3872674a8086e18ebe07abeac74 (R26-F).
Version the integrated SDK as 1.1.0-lab.1 Linux x86-64, retaining the
exact frozen native selector, Core and 20-entry R26-F catalog; legacy
catalogs and the separate add64 demonstration remain digest pinned. Package
existing native tools, required R23-A storage/network components, ABI,
examples, literal request records, licenses, exact source provenance,
manifest and deterministic archive; no compiler or assembler. Python is
external packaging, fixture layout and test only. Do not replace the DBES
release candidates or imply production trust.

Rebuild each reviewed R26-A–F native consumer from a clean SDK extraction,
compare exact bytes and Core inspection/representation, run independent
end-to-end functional examples, and verify migration of compatible historical
requests to the canonical catalog without changed ELF bytes. Build a new
Text Fingerprint native consumer combining SHA-256, UTF-8, I/O and owned
resource/lifecycle components: 0..65536 bytes valid UTF-8 -> 48-byte exact
counts and SHA-256; reject invalid, oversize, I/O and cleanup errors.
Replay all six prior milestone verifiers and capture exact results, retaining
any environment blocker rather than claiming a pass. Verify deterministic
archives, independently pinned manifest, rejected corruption/unsafe extraction,
actual runtime and no implicit execution. Record supported/unsupported
capabilities and outstanding physical, hosted, production and OS gates.
