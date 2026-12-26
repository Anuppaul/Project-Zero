#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d "$PWD/.r27b-verify.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT HUP INT TERM
(cd r27b && sha256sum -c SHA256SUMS)
python3 r26g/verify_archive.py r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz --archive-sha 0b8394461586c39d83f431b81268009c33bacd1f274c1e0f10ce3226968c021b --manifest-sha 181ce42d09a6874de9d49f8c0ea7725ffa568b10660a78b4063b7b4beab52035 --out "$tmp/kit"
python3 r27b/layout.py "$tmp/gate"
cmp r27b/dbes-host-gate "$tmp/gate"
python3 -c 'from pathlib import Path; p=Path("r27b"); assert bytes.fromhex((p/"dbes-host-gate.hex").read_text())==(p/"dbes-host-gate").read_bytes()'
python3 r27b/test.py --kit "$tmp/kit" --report "$tmp/cases.csv"
cmp r27b/cases.csv "$tmp/cases.csv"
printf '%s\n' 'R27-B verified exact gateway, exact kit, identical case matrix and actual MCP.'
