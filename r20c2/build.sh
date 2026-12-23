#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
stats() {
    cat lib/stats.z
    # Reuse the original C1 component (only entry label changes; initializer shared).
    sed -e '1d' -e 's/:\.wR /:.wB :.wR /' ../r20c/stats.z
}
case "${1:-}" in
 stats) { printf '+Pdprintf;\n'; cat ../r20/lib/stream.z; stats; cat app/stats.z; } ;;
 audit) { printf '+Pdprintf;\n'; cat ../r20/lib/{stream,crc}.z; stats; cat app/audit.z; } ;;
 abi) { cat ../r20/lib/{stream,crc}.z; stats; cat app/abi.z; } ;;
 *) exit 2 ;;
esac | ../r20b/zero-cli
