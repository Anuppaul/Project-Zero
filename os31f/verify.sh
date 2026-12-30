#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31e/verify.sh
python3 -B os31f/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31f/BOOTX64.EFI
cmp "$work/project-zero-r31f.img.gz" os31f/project-zero-r31f.img.gz
echo 'PASS exact R31-F EFI and GPT/FAT32 rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31f.img.gz" "$work/BOOTX64.EFI"
python3 -B os31f/test_ipc.py
python3 -B -u os31f/vm_check.py
python3 -B -u os31f/capacity_check.py
