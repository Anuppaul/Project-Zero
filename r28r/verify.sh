#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r28r-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
sha256sum -c r28r/SOURCE-SHA256SUMS
(cd r28r && sha256sum -c SHA256SUMS)
python3 -B r28r/lab_setup.py "$tmp/lab"
node r28r/wire-client.mjs "$tmp/lab" "$tmp/lab/node-out" "$(command -v python3)" > "$tmp/node-evidence.json"
# Strict client returns 3 on observed sandbox prerequisite, never automatic fallback.
set +e
python3 -B r28r/codex-client.py --fixture "$tmp/lab" --work "$tmp/lab/codex" --report "$tmp/codex-evidence.json" --require-thread
code=$?
set -e
[ "$code" -eq 0 ] || [ "$code" -eq 3 ]
python3 -B r28r/dependencies.py "$tmp/lab" "$tmp/dependency-evidence.json"
set +e
python3 -B r28r/physical.py --fixture "$tmp/lab" --report "$tmp/physical-preflight.json"
code=$?
set -e
[ "$code" -eq 3 ]
python3 -B r28r/test_receipts.py "$tmp/lab" "$tmp/receipt-cases.csv" "$tmp/synthetic-receipt.json"
cmp r28r/receipt-cases.csv "$tmp/receipt-cases.csv"
cmp r28r/synthetic-receipt.json "$tmp/synthetic-receipt.json"
python3 -B r28r/audit.py --evidence "$tmp" --out "$tmp/gate-audit.json"
python3 -B r28r/test_audit.py "$tmp/audit-cases.csv"
cmp r28r/audit-cases.csv "$tmp/audit-cases.csv"
# Raw observations can vary across clients, versions and process maps.
# Independently verify the fresh schema/status; compare stable case identities.
python3 -B - "$tmp" <<'PY'
import json,pathlib,sys
p=pathlib.Path(sys.argv[1]);r=pathlib.Path('r28r')
def get(d,n):return json.loads((d/n).read_text())
assert get(p,'node-evidence.json')['results']==get(r,'node-evidence.json')['results']
fresh=get(p,'codex-evidence.json');old=get(r,'codex-evidence.json')
assert {x['case'] for x in old['results']}<={x['case'] for x in fresh['results']}
assert get(p,'dependency-evidence.json')['native_ELFs']==get(r,'dependency-evidence.json')['native_ELFs']
assert get(p,'gate-audit.json')['project_complete'] is False
print('Fresh independent Node, Codex, dependency and gate evidence checked; dynamic observations are separate.')
PY
if [ "$#" -eq 0 ]; then
 ./r28q/verify.sh > "$tmp/r28q-replay.txt"
 cmp r28r/r28q-replay.txt "$tmp/r28q-replay.txt"
else
 [ "$#" -eq 1 ] && [ "$1" = '--new-only' ]
fi
echo 'R28-R current release audit and external receipt contracts reproduced; production/physical/hosted not certified.'
