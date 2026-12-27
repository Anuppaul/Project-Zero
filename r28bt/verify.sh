#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 2 ]
sha256sum -c r28bt/SOURCE-SHA256SUMS
(cd r28bt && sha256sum -c SHA256SUMS)
./r28bt/replay.sh "$1" "$2"
echo 'R28-BT: exact same-host candidate distribution, installation, and disabled rollback; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
