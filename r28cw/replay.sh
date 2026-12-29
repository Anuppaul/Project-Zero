#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")/.."
[ "$#" -eq 1 ]
output=$(realpath -m "$1")
[ ! -e "$output" ]
[ "$(findmnt -fn -o FSTYPE -T "$PWD")" = ext4 ]
[ "$(findmnt -fn -o FSTYPE -T /dev/shm)" = tmpfs ]
disk=$(mktemp -d "$PWD/.r28cw-XXXXXXXX")
ram=''
trap 'rm -rf "$disk"; if [ -n "$ram" ]; then rm -rf "$ram"; fi' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
ram=$(mktemp -d /dev/shm/pz-r28cw-XXXXXXXX)
python3 -B r28r/lab_setup.py "$disk/fixture"
unshare -Urn python3 -B r28cw/test.py "$disk/fixture" "$disk" "$ram" "$disk/result.json"
python3 -B - "$disk/fixture" <<'PY'
import sys,pathlib
sys.path.insert(0,'r28r')
import lab_setup
lab_setup.exact(pathlib.Path(sys.argv[1]))
PY
cp "$disk/result.json" "$output"
