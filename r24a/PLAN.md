# R24-A frozen implementation and acceptance plan
Parent 4093ef702cf1694a33a22b396ab8862720ba901d. Linux x86-64 first.

Deliver a native PZ-BGF/1 lossless byte-record receiver, not an instruction generator. Input is header "PZ-BGF/1 linux-x86_64-elf" LF, exact canonical decimal output size LF, then 1..8192 h/z/c records each terminated LF, EOF required; max wire 3 MiB. Exact expansion matches historical reference. No output until complete basic ELF validation, exclusive non-executable output, reject malformed or oversize input, preserve existing file. No execution; external digest/inspection harness.

Independent app frozen below before authoring. No prebuilt application dictionary. AI authors literal x86-64 instruction bytes, external layout resolves explicit address fixups and packs ELF, exports literal records. Native receiver only expands records, never chooses instructions or relocations. Test app independently, then implement bounded change request and preserve both byte streams. C -O0/-O3 comparison for decoder and app. Actual isolated chroot execution and test expected outputs. No provider token count assumed.
