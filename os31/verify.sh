#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
python3 -B os31-authority/build.py "$work/authority.bin"
python3 -B os31-schedule/build.py "$work/schedule.bin"
python3 -B os31/memory.py "$work/memory.bin"
for name in authority schedule memory; do cmp "$work/$name.bin" "os31/$name.bin"; done
cmp os31/authority.bin os31-authority/authority.bin
cmp os31/schedule.bin os31-schedule/schedule.bin
python3 -B os31/dispatch.py "$work/dispatch.bin"
python3 -B os31/payload.py "$work/payload.bin"
cmp "$work/dispatch.bin" os31/dispatch.bin
cmp "$work/payload.bin" os31/payload.bin
python3 -B os31-boot/build.py "$work/reference.EFI"
cmp "$work/reference.EFI" os31-boot/BOOTX64.EFI
python3 -B os31-boot/build.py "$work/BOOTX64.EFI" --payload "$work/payload.bin"
cmp "$work/BOOTX64.EFI" os31/BOOTX64.EFI
cmp os31/BOOTX64.EFI os31-boot/INTEGRATED.EFI
python3 -B os31/media.py "$work/BOOTX64.EFI" "$work/disk.img.gz"
cmp "$work/disk.img.gz" os31/project-zero-r31a.img.gz
echo 'PASS byte-exact rebuild of components, EFI and GPT/FAT32 image'
python3 -B os31-authority/test.py
python3 -B os31-schedule/test_schedule.py
python3 -B os31/test_memory.py
python3 -B os31/test_dispatch.py
python3 -B os31/test_payload.py
python3 -B os31-boot/verify.py
python3 -B os31-boot/verify.py --image "$work/BOOTX64.EFI" --integrated
python3 -B os31/test_media.py "$work/disk.img.gz" "$work/BOOTX64.EFI"
python3 -B os31-boot/audit_media.py "$work/disk.img.gz" "$work/BOOTX64.EFI"
