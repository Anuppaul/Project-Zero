#!/bin/sh
# Guest execution is mandatory. No mock fallback or automatic download.
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31/verify.sh
python3 -B os31b/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31b/BOOTX64.EFI
cmp "$work/project-zero-r31b.img.gz" os31b/project-zero-r31b.img.gz
echo 'PASS byte-exact R31-B rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31b.img.gz" "$work/BOOTX64.EFI"
python3 -B os31b/test_entry.py
python3 -B -u os31b/vm.py
python3 -B os31b/serial_check.py
