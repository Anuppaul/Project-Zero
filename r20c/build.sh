#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
case "${1:-stats}" in
 stats) { printf '+Pdprintf;\n'; cat ../r20/lib/stream.z stats.z ../r20/app/stats.z; } ;;
 abi) cat ../r20/lib/{stream,crc}.z stats.z abi.z ;;
 *) exit 2 ;;
esac | ../r20b/zero-cli
