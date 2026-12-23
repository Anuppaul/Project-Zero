#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
stats() {
  cat ../r20c2/lib/stats.z lib/avx.z
  sed -e '1d' -e 's/:\.wR /:.wB :.wR /' ../r20c/stats.z
}
case "${1:-}" in
stats) { printf '+Pdprintf;\n'; cat ../r20/lib/stream.z; stats; cat lib/reader.z; sed -e 's/\/.wP/\/.qP/g' -e 's/\/.sR/\/.hR/g' ../r20c2/app/stats.z; } ;;
audit) { printf '+Pdprintf;\n'; cat ../r20/lib/{stream,crc}.z; stats; cat lib/reader.z; sed -e 's/\/.wP/\/.qP/g' -e 's/\/.sR/\/.hR/g' ../r20c2/app/audit.z; } ;;
abi) { cat ../r20/lib/{stream,crc}.z; stats; cat lib/reader.z; sed -e 's/\/.wP/\/.qP/g' -e 's/\/.sR/\/.hR/g' ../r20c2/app/abi.z; } ;;
*) exit 2 ;;
esac | ../r20b/zero-cli
