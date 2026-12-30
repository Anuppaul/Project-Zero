#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31h/verify.sh
python3 -B os31i/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31i/BOOTX64.EFI
cmp "$work/project-zero-r31i.img.gz" os31i/project-zero-r31i.img.gz
python3 -B os31-boot/audit_media.py "$work/project-zero-r31i.img.gz" "$work/BOOTX64.EFI"
python3 -B os31i/test_netservice.py
python3 -B -u os31i/driver_check.py
python3 -B -u os31i/lifecycle_check.py
python3 -B -u os31i/network_check.py
