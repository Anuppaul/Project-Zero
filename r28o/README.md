# R28-O · Verified host-overlay execution admission

New detached static literal native source admitter (10,216 B) verifies exact installed R28-N overlay, produces 30,144 B sealed-source snapshot (29,904 B exact R28-M host code + 240 B fixed header). Optional separately trusted Python launcher reads the snapshot only, independently verifies all four sources, loads immutable source bytes and retains cooperative overlay leases across CLI/MCP session. R28-N archive, R28-M scripts and R28-L dispatcher are unchanged.

Use python3 -I -B r28o/host_launch.py --overlay-parent "$overlay_parent" verify to check admission; [ABI.md](ABI.md) has full CLI/MCP examples. Do not launch installed scripts directly if verified source handoff is desired. Existing native runtime remains independent of Python; optional launcher uses procfs descriptor anchors and trusted interpreter/dependencies.

Evidence: 10 artifact, 119 native admission/security, 36 actual CLI/MCP, 38 loader fault groups = 203 new. Full R28-N 583 prior groups replayed, 786 total. Reproduce ./r28o/verify.sh. [Research report](../research/R28-O.md) and [limitations](DEPENDENCIES.md).
