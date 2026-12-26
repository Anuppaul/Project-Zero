# R28-P · Detached host launch kit native bootstrap
Exact static Linux x86-64 SysV binary templates from R28-K, with distinct fixed archive catalog, root names, offsets and recovery magic. FD3 must be an already-open caller-owned private 0700 administrative parent; FD0,1,2 open. Exactly one selector. No path argument or ambient search.
- Deploy: admit (exact archive on stdin, read only), stage (exact archive on stdin, exclusive creation), publish (no replace), inspect (read-only exact state), sync-published (explicit re-sync).
- Recovery: inventory (104-byte PZHLIR01 report: 8-byte magic + 3 32-byte slots), retain/restore (16-byte little-endian device/inode guard). Partial residue retained but never restored as complete.
- Slots: .pz-dbes-host-launch-kit-stage-1.1.0-lab.1, project-zero-dbes-host-launch-kit-1.1.0-lab.1-linux-x86_64, .pz-dbes-host-launch-kit-retained-1.1.0-lab.1. Distinct from control and overlay.
- Success messages follow R28-K/R28-N with the new exact names; refusal exit 1 with empty stdout/stderr. Inventory reports exact/invalid/absent slot state. No signing or runtime execution.
- Installed R28-O native source admitter and launcher contracts unchanged; see archive docs.
