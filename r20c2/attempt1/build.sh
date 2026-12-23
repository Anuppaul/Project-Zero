#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
stats() { cat stats.z; sed -e '1d' -e 's/:\.wR /:.wB /' ../../r20c/stats.z; }
case "${1:-}" in
 stats) { printf '+Pdprintf;\n'; cat ../../r20/lib/stream.z; stats; cat ../../r20/app/stats.z; } ;;
 audit) { printf '+Pdprintf;\n'; cat ../../r20/lib/{stream,crc}.z; stats; cat audit.z; } ;;
 abi) { cat ../../r20/lib/{stream,crc}.z; stats; cat ../../r20c/abi.z; } ;;
 *) exit 2 ;;
esac | ../../r20b/zero-cli
