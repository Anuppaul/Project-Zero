#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31j/verify.sh
python3 -B os31k/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31k/BOOTX64.EFI
cmp "$work/project-zero-r31k.img.gz" os31k/project-zero-r31k.img.gz
python3 -B os31-boot/audit_media.py "$work/project-zero-r31k.img.gz" "$work/BOOTX64.EFI"
PYTHONPATH=os31k python3 -B - <<'PY'
import gzip, pathlib, app_check as a
assert gzip.decompress(pathlib.Path('os31k/pzapps.img.gz').read_bytes()) == a.volume(a.files(a.packages()))
PY
python3 -B -u os31k/service_check.py
python3 -B -u os31k/service_check.py --vm
python3 -B -u os31k/app_check.py
python3 -B -u os31k/loader_check.py
python3 -B -u os31k/budget_check.py --mode budget --repeats 3
python3 -B -u os31k/budget_check.py --mode calls --repeats 3
python3 -B -u os31k/integration_check.py
