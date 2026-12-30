#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31f/verify.sh
python3 -B os31g/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31g/BOOTX64.EFI
cmp "$work/project-zero-r31g.img.gz" os31g/project-zero-r31g.img.gz
echo 'PASS exact R31-G EFI and GPT/FAT32 rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31g.img.gz" "$work/BOOTX64.EFI"
python3 -B -u os31g/vm_check.py
python3 -B -u os31g/discovery_check.py
python3 -B -u os31g/block_replay.py
python3 -B -u os31g/console_check.py
