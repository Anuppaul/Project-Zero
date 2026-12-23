#!/bin/bash
# Explicit local-host operation. No host raw disks or boot configuration touched.
set -euo pipefail
cd "$(dirname "$0")"
if [[ "${1:-}" == --install ]]; then
    shift
    sudo apt-get update
    sudo apt-get install qemu-system-x86 e2fsprogs busybox-static kmod zstd
fi
if [[ $# -ne 1 ]]; then echo "Usage: bash setup-vm.sh [--install] NEW_RESULTS_DIRECTORY" >&2; exit 2; fi
for tool in qemu-system-x86_64 mkfs.ext4 busybox modprobe zstd python3; do
    command -v "$tool" >/dev/null || { echo "Missing $tool; use --install on an authorized Debian/Ubuntu host." >&2; exit 1; }
done
results=$(realpath -m "$1")
[[ ! -e "$results" ]] || { echo "Results directory already exists." >&2; exit 1; }
version=$(uname -r)
kernel=/boot/vmlinuz-$version
[[ -f "$kernel" && -d /lib/modules/$version ]] || { echo "Matching installed kernel/modules required." >&2; exit 1; }
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
if [[ -r "$kernel" ]]; then cp "$kernel" "$tmp/vmlinuz"; else
    # Read-copy only the installed kernel to the user's disposable directory.
    sudo install -o "$(id -u)" -g "$(id -g)" -m 600 "$kernel" "$tmp/vmlinuz"
fi
python3 powercut.py --kernel "$tmp/vmlinuz" --busybox "$(command -v busybox)" --modules-version "$version" --out "$results" --timeout 180
