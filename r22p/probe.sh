#!/bin/sh
set -u
uname -smr
ldd --version | head -1
python3 --version
for p in /dev/tpm0 /dev/tpmrm0 /sys/class/tpm; do
 if test -e "$p"; then printf '%s present\n' "$p"; else printf '%s absent\n' "$p"; fi
done
for x in swtpm tpm2_getcap tpm2_nvread tpm2_nvincrement; do
 if command -v "$x" >/dev/null; then printf '%s available\n' "$x"; else printf '%s unavailable\n' "$x"; fi
done
