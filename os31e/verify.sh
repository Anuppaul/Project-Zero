#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31d/verify.sh
python3 -B os31e/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31e/BOOTX64.EFI
cmp "$work/project-zero-r31e.img.gz" os31e/project-zero-r31e.img.gz
echo 'PASS exact R31-E EFI and GPT/FAT32 rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31e.img.gz" "$work/BOOTX64.EFI"
python3 -B os31e/test_address_spaces.py
python3 -B os31e/test_entry.py
python3 -B -u os31e/vm_check.py
