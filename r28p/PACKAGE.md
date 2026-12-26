# Project Zero DBES · Verified host-launch kit 1.1.0-lab.1

Detached Linux x86-64 public laboratory launch kit. It contains the exact frozen R28-O native source admitter and optional trusted host launcher, optional MCP dependency declaration, contracts/licenses, and exact upstream R28-N overlay and R28-K control manifest/bootstrap records. It does not redistribute the upstream archives or their deployment tools.

Install using the separately trusted R28-P native deploy/recovery bootstrap. Verify the installed kit with native inspect before use. With the R28-N overlay, R28-K control distribution and signed active managed release already installed using their own trusted native bootstraps:

    python3 -I -B "$kit/launch/host_launch.py" --overlay-parent "$overlay_parent" verify
    python3 -I -B "$kit/launch/host_launch.py" --overlay-parent "$overlay_parent" cli --control "$control" --parent "$managed" --anchor "$anchor" --version 2 contract
    python3 -I -B "$kit/launch/host_launch.py" --overlay-parent "$overlay_parent" mcp --control "$control" --parent "$managed" --anchor "$anchor" --out "$out"

The native admitter is resolved next to the launcher and pinned by the exact R28-O code. For CLI without MCP use -I -S -B. The installed launch kit's host launcher and interpreter remain explicitly trusted; the native installation check is not a continuous launcher-script seal. The admitted overlay sources themselves use R28-O's verified immutable snapshot.

Obtain all archive and bootstrap identities via a trusted independent channel. Copied upstream trust records are compatibility pins, not new signatures. No automatic downloads, interpreter or dependency wheels, candidate execution, production trust or physical/hosted acceptance.
