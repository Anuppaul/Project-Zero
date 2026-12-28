#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
strict=0
if [ "${1:-}" = "--require-external" ]; then strict=1; shift; fi
[ "$#" -eq 2 ]
sha256sum -c r28bu/SOURCE-SHA256SUMS
(cd r28bu && sha256sum -c SHA256SUMS)
./r28bu/replay.sh "$1" "$2"
echo 'R28-BU: verified same-host backup-only recovery rehearsal; production NOT_ACCEPTED.'
if [ "$strict" -eq 1 ]; then exit 3; fi
