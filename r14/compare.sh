#!/bin/bash
# Local X11 benchmark in a fresh directory. No changes to desktop settings.
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-"local-$(date -u +%Y%m%dT%H%M%SZ)"}
mkdir -- "$out"
home=$(mktemp -d)
trap 'rm -rf "$home"' EXIT
export HOME="$home" XDG_DATA_HOME="$home/data" XDG_CACHE_HOME="$home/cache"
export XDG_CONFIG_HOME="$home/config" GSETTINGS_BACKEND=memory NO_AT_BRIDGE=1
export GTK_A11Y=none G_DEBUG=fatal-warnings GDK_BACKEND=x11 LC_ALL=C.UTF-8
{
  cat /etc/os-release
  uname -srmo
  sha256sum ../r13/resources resources
  getconf CLK_TCK
  ldd ./resources
} > "$out/environment.txt"
xvfb-run -a -s '-noreset -screen 0 1400x1050x24' \
  python3 bench.py --r13 ../r13/resources --r14 ./resources --out "$out"
python3 summarize.py "$out" | tee "$out/summary.csv"
