#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31i/verify.sh
python3 -B os31j/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31j/BOOTX64.EFI
cmp "$work/project-zero-r31j.img.gz" os31j/project-zero-r31j.img.gz
python3 -B os31-boot/audit_media.py "$work/project-zero-r31j.img.gz" "$work/BOOTX64.EFI"
python3 -B -u os31j/text_check.py
python3 -B -u os31j/window_check.py
python3 -B -u os31j/driver_check.py
python3 -B -u os31j/text_vm_check.py
python3 -B -u os31j/gui_check.py
python3 -B -u os31j/regression_check.py
