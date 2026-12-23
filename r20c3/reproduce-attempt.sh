#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-}" in
 attempt1|attempt2) fragment="$1/avx.z";;
 attempt3) fragment=lib/avx.z;;
 *) exit 2;;
esac
stats() { cat ../r20c2/lib/stats.z "$fragment"; sed -e '1d' -e 's/:\.wR /:.wB :.wR /' ../r20c/stats.z; }
case "${2:-}" in
stats) { printf '+Pdprintf;\n'; cat ../r20/lib/stream.z; stats; sed 's/\/.wP/\/.qP/g' ../r20c2/app/stats.z; } ;;
audit) { printf '+Pdprintf;\n'; cat ../r20/lib/{stream,crc}.z; stats; sed 's/\/.wP/\/.qP/g' ../r20c2/app/audit.z; } ;;
abi) { cat ../r20/lib/{stream,crc}.z; stats; sed 's/\/.wP/\/.qP/g' ../r20c2/app/abi.z; } ;;
*) exit 2;;
esac | ../r20b/zero-cli
