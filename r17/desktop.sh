#!/usr/bin/env bash
# Run in an isolated X11/XWayland test login. The keyboard driver changes focus.
set -euo pipefail
cd "$(dirname "$0")"
: "${DISPLAY:?An active X11 display is required}"
out=${1:-local}
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export XDG_DATA_HOME="$tmp/data" XDG_CONFIG_HOME="$tmp/config" XDG_CACHE_HOME="$tmp/cache"
export GDK_BACKEND=x11 G_DEBUG=fatal-warnings NO_AT_BRIDGE=1 GSETTINGS_BACKEND=memory LC_ALL=C.UTF-8
args=()
if [[ -n ${DISPLAY_PID:-} ]]; then args+=(--display-pid "$DISPLAY_PID"); fi
if [[ -n ${COMPOSITOR_PID:-} ]]; then args+=(--compositor-pid "$COMPOSITOR_PID"); fi
{
  grep '^PRETTY_NAME=' /etc/os-release
  uname -srmo
  grep -m1 'model name' /proc/cpuinfo || true
  echo "display session ${XDG_SESSION_TYPE:-unknown}"
  echo "display observer ${DISPLAY_PID:+enabled}"
  echo "compositor observer ${COMPOSITOR_PID:+enabled}"
  xdotool getdisplaygeometry
  getconf CLK_TCK
} > "$out/environment.txt"
python3 scale.py --out "$out" --rounds "${ROUNDS:-3}" --seconds "${SECONDS_PER_VIEW:-30}" "${args[@]}"
python3 report.py "$out"
python3 interaction.py --out "$out"
