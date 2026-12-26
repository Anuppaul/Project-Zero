# R28-S — Native GUI keyboard and close acceptance

[Research](../research/R28-S.md) · [ABI](ABI.md) · [Plan](PLAN.md) · [Dependencies](DEPENDENCIES.md) · [Actual focus screenshot](focus.png)

Distinct Inventory Tally v3, directly authored in literal x86-64 machine bytes. The previously verified Inventory Tally v2 and released DBES delivery are untouched. New keyboard navigation, focus indicator, dynamic core keymap refresh and standard WM_DELETE_WINDOW handshake; old mouse/export/reset behavior retained.

Run `./r28s/verify.sh` from a trusted checkout in a Linux x86-64 lab with the dependencies above. `--new-only` omits the separately retained full R28-R replay. Fresh native installation, exact build/reversible repairs, explicit non-executable save and reviewed-copy execution in a private authenticated Xorg display are part of the check. Screenshot pixels are checked in the live harness; screenshot bytes are evidence, not an environment-portable golden image. The old mouse harness's historical labels call the candidate “v2”; in compatibility-gui.txt that argument is the reviewed v3.

Do not infer production readiness, physical accessibility or external model acceptance. No new release packaging or framework/runtime dependency.
