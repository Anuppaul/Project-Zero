# R28-Z — native report publication and exact-byte resync

[Research](../research/R28-Z.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Publication cases](publication.txt) · [Crash/fault cases](fault.txt)

The static 21,293-byte direct-machine-code publisher is a separate application; R28-Y remains unchanged. It embeds the same three exact approved images, preserves both-child raw wait status admission, and publishes the admitted report into a caller-granted directory descriptor. No arbitrary path or executable launch, no compiler/assembler, dynamic library, runtime shell or interpreter.

    # DISPLAY_FD is already connected and authorized; stdin is empty or the
    # existing exact 16-byte cookie followed by EOF.
    ./r28z/fixtures/report-publisher.elf summary 60 inventory.json 3<&"$DISPLAY_FD" 4<"$REPORT_DIR"

The publisher uses fd4 as directory authority, not a path argument. It creates an anonymous O_TMPFILE inode, writes the admitted report, sets owner-only mode, syncs, links to a safe single-component name with no replacement, verifies the linked identity, and syncs file and directory. No report to stdout. Exit 7 means a name conflict; exit 8 means publication/sync state uncertain (file may be present and complete), never blindly delete or overwrite. Kernel/filesystem/permissions must support O_TMPFILE, linkat(AT_EMPTY_PATH), and fsync; no named-temp or procfs fallback. Fsync is not a hard-real-time operation and lab sync success is not physical power-loss evidence.

Explicit exact-byte resync example, if the operator independently knows the intended bytes:

    # EXPECTED_HEX is canonical lowercase hex of the exact expected file, including LF.
    ./r28z/fixtures/report-publisher.elf resync inventory.json "$EXPECTED_HEX" 4<"$REPORT_DIR"

Resync verifies existing regular owner-only single-link file identity and exact supplied bytes, then syncs file and directory; it does not recreate a missing report and does not prove producer provenance. No display descriptor needed.

Run ./r28z/verify.sh in an authorized Linux x86-64 lab; --new-only skips complete prior R28-Y replay; --require-production exits 3 (production NOT_ACCEPTED). For retained evidence:

    python3 -B r28z/test.py ./.r28z-owner-work ./.r28z-owner-evidence

Fresh disposable directories, authorized private Xorg only. Physical power loss, local filesystem display path, hosted provider and production gates remain open.
