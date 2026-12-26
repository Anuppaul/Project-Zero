# R28-K acceptance plan

1. Preserve exact R28-E/G/H/J executables, host adapters, RC2 and
   1.1 payload archives, and all previous authority/evidence.
2. Deterministic detached archive with immutable provenance,
   native/host/payload/doc footprint; no bootstrap digest cycle.
3. Literal static native pinned admission, extraction, publication
   and guarded recovery with distinct fixed names/magic.
4. Independent strict archive/installed checks, negative pin,
   metadata, malformed archive, payload identity, every file and
   directory mutation, crash and real syscall denials.
5. Actual static bootstrap from clean no-library/no-procfs chroot,
   then installed native lifecycle/signed activation/leased native
   authoring from minimal loader/libsodium/libc jail without repo
   runtime. Test real installed optional CLI/MCP separately.
6. External public-lab-only composite-record fixture,
   reproduce exact archive, metadata, ELF, hex, matrices,
   verify remote repository hashes without rewriting frozen files.
7. Keep production trust, hostile-host, physical/hosted gates open.
