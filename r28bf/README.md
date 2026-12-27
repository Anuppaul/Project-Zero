# R28-BF — Native stored supervised resync workflow coordinator

46,205-byte direct literal Linux x86-64 static ELF. One native command
coordinates an already stored first-tier recovery envelope through four
exact pinned native executable images: R28-AZ sealed supervisor,
R28-BB guarded publication, R28-BC independent stored inspection,
R28-BD guarded stored resync. All sealed before any child; exact captured
supervisor envelope sealed as publication stdin. Derives digest from
that captured envelope and device/inode from independent inspection;
compares publication/inspection/final report bytes and actual waits.
No Python or shell in runtime; Python only external layout/test oracle.
No new receipt format or changes to predecessor binaries.

28 candidate test groups: 18 native (actual busy, faults at all seven
sync boundaries, four outer child exec refusals, actual cancellation,
timeout, parent death, corruption/replacement, seals, output delivery),
four actual private Xorg and six installed native-author groups.

This is the stored-envelope subworkflow, not a complete owner desktop or
first-tier recovery/publication coordinator. R28-BG will address the
first-tier recovery and original publication handoff. No automatic
retry, rollback, cleanup, physical durability or production claim.
[ABI](ABI.md). Run ./r28bf/verify.sh in private lab; --new-only skips
frozen regression; --require-external exits 3 after bounded checks.
