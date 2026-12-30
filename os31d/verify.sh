#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31c/verify.sh
python3 -B os31d/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31d/BOOTX64.EFI
cmp "$work/project-zero-r31d.img.gz" os31d/project-zero-r31d.img.gz
echo 'PASS exact R31-D EFI and GPT/FAT32 rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31d.img.gz" "$work/BOOTX64.EFI"
python3 -B os31d/test_descriptors.py
python3 -B os31d/test_entry.py
python3 -B -u os31d/vm_check.py
python3 -B -u os31d/timer_check.py
