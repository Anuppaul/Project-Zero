#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31g/verify.sh
python3 -B os31h/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31h/BOOTX64.EFI
cmp "$work/project-zero-r31h.img.gz" os31h/project-zero-r31h.img.gz
python3 -B os31-boot/audit_media.py "$work/project-zero-r31h.img.gz" "$work/BOOTX64.EFI"
python3 -B os31h/test_namespace.py
python3 -B os31h/test_transaction.py
python3 -B -u os31h/verify_fs.py
python3 -B -u os31h/fixture_check.py
python3 -B os31h/layout.py "$work" --service
cmp "$work/BOOTX64-service.EFI" os31h/BOOTX64-service.EFI
cmp "$work/project-zero-r31h-service.img.gz" os31h/project-zero-r31h-service.img.gz
python3 -B os31-boot/audit_media.py "$work/project-zero-r31h-service.img.gz" "$work/BOOTX64-service.EFI"
python3 -B -u os31h/service_check.py
