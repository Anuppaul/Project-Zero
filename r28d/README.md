# R28-D — native host gateway, security and dependency acceptance
Fixed host executable identity gap without changing R28-A/B/C or creating an installer variant. Native sealed gateway dispatches exact Core/SDK/receiver; both actual MCP tool generations use it.

Publish exact R28-A via R28-B, select candidate root and separate private artifact dir. From repo:
```sh
python3 -S r28d/author.py --candidate "$CANDIDATE" contract
python3 -S r28d/author.py --candidate "$CANDIDATE" build "$CANDIDATE/r27a/fixtures/v2.pzs"
python3 r28d/server.py --candidate "$CANDIDATE" --out "$ARTIFACTS"
```
Last command is optional MCP stdio. Original archive host scripts are historical; new overlay must be explicitly selected. Native gate has no Python dependency; Python optional host protocol/transport only.

Reproduce: sh r28d/verify.sh. Replays previous full lifecycle, exact native rebuild, actual CLI/MCP and environment-specific dependency inventory. Same installed Python/dependency profile required for inventory replay. python3 r28d/inventory.py /tmp/pz-inventory --require-clean returns 2 when installed RECORD discrepancies remain. Current observed certifi CA bundle mismatch blocks clean optional production dependency attestation; do not change managed certificate material to manufacture a pass. Observed version pins are not a trusted wheel hash lock.

[ABI](ABI.md) · [Security](SECURITY.md) · [Report](../research/R28-D.md) · [Cases](run/cases.csv) · [Inventory](run/inventory.json)
