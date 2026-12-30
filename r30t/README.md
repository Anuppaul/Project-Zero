# R30-T · native composition display

[Research evidence](../research/R30-T.md) · [ABI](display-state.md) · [Catalog audit](audit/AUDIT.md)

The direct-machine-code ID 293 connects ID 288 editing state with ID 290 native glyph shaping. The static ime-display client accepts a binary editing state and exports glyph rows including caret, preedit and selection metadata.

[Linux x86-64 kit](dist/project-zero-expanded-r30t-lab-linux-x86_64.tar.gz): 2,628,935 bytes, SHA-256 `207d4754b73ec990e5585796089ef168b1de5ea06483f2225f6b78cbc2b01909`.

Run `sh r30t/verify.sh` from the repository with the pinned predecessor and the documented R30-S test dependencies installed.

On an authorized Linux x86-64 Wayland desktop with Xwayland, Xlib and Xtst available, run from the repository root without sudo:

    python3 -B r30t/owner_xwayland.py --run --output xwayland-receipt.json

This opens a test window on a private child Xwayland server, not the owner's X server. The script has been tested for fail-closed cloud preflight and the shared native lifecycle on private Xorg; the actual rootful Xwayland branch has not run in this environment. The rootless compositor/IME integration remains separate. Do not treat BLOCKED or a regression-only receipt as acceptance.
