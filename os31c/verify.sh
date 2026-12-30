#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
sh os31b/verify.sh
python3 -B os31c/phys.py "$work/phys.bin"
python3 -B os31c/arena.py "$work/arena.bin"
cmp "$work/phys.bin" os31c/phys.bin
cmp "$work/arena.bin" os31c/arena.bin
python3 -B os31c/layout.py "$work"
cmp "$work/BOOTX64.EFI" os31c/BOOTX64.EFI
cmp "$work/project-zero-r31c.img.gz" os31c/project-zero-r31c.img.gz
echo 'PASS exact physical allocator, arena, EFI, GPT/FAT32 rebuild'
python3 -B os31-boot/audit_media.py "$work/project-zero-r31c.img.gz" "$work/BOOTX64.EFI"
python3 -B os31c/test_phys.py
python3 -B os31c/test_arena.py
python3 -B os31c/test_entry.py
python3 -B -u os31c/vm_check.py
