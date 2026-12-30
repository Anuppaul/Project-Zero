#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
unset PYTHONOPTIMIZE
umask 077
tmp=$(mktemp -d "$PWD/.r30q.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
old=project-zero-expanded-r30n-lab-linux-x86_64
new=project-zero-expanded-r30q-lab-linux-x86_64
echo "e84bdf9e6bb3bc8afe10ab25309d88209f2b5f94a7eaf6777e4c64a2f7c33e2e  r30next/dist/$old.tar.gz" | sha256sum -c -
sha256sum -c --quiet r30q/SHA256SUMS
tar -xzf "r30next/dist/$old.tar.gz" -C "$tmp"
base="$tmp/$old"
candidate="$tmp/$new"
python3 -B r30q/build.py "$base" "$tmp/build"
python3 -B r30q/window.py "$tmp/build/expanded.pzc" "$tmp/build/ime-window"
for f in ime-scalar ime-window expanded.pzc; do cmp "r30q/$f" "$tmp/build/$f"; done
python3 -B r30q/package.py "$tmp/build" "$tmp/dist"
cmp "r30q/dist/$new.tar.gz" "$tmp/dist/$new.tar.gz"
tar -xzf "$tmp/dist/$new.tar.gz" -C "$tmp"
(cd "$candidate" && sha256sum -c --quiet SHA256SUMS)
apps="$candidate/examples"
catfile="$candidate/catalogs/expanded.pzc"
python3 -B r30q/test_legacy.py "$base" "$catfile"
python3 -B r30q/test_host.py "$apps/ime-window"
python3 -B r30q/test_consumer.py "$candidate" "$apps/ime-scalar" "$tmp/timings.json"
/usr/bin/python3 -B r30q/test_surrounding.py "$catfile" "$apps/ime-window"
timeout 40 /usr/bin/python3 -B r30q/test_gtk.py "$candidate" "$apps/ime-scalar"
timeout 50 /usr/bin/python3 -B r30q/test_desktop.py "$apps/ime-window" "$tmp/preview.png"
if cmp -s r30q/preview.png "$tmp/preview.png"; then
    echo 'Desktop capture identical to reference'
else
    echo 'Desktop capture differs from reference. Check host font and GTK versions.' >&2
    [ "${STRICT_PIXELS:-0}" = 0 ] || exit 1
fi
for t in database workers media display textinput; do
    timeout 75 python3 -B "r30next/test_$t.py" "$apps"
done
timeout 30 /usr/bin/python3 -B r30next/test_gtk.py "$apps"
timeout 30 /usr/bin/python3 -B r30next/test_gtk_live.py "$apps"
timeout 30 python3 -B r30next/test_card.py "$apps" "$tmp/ime.png"
cmp r30next/ime.png "$tmp/ime.png"
timeout 40 python3 -B r30gk/test.py "$apps" "$tmp/paint.png"
cmp r30gk/paint.png "$tmp/paint.png"
timeout 40 python3 -B r30gk/network_test.py "$apps"
timeout 40 python3 -B r30gk/gui_test.py "$apps" "$tmp/motion.png"
cmp r30gk/motion.png "$tmp/motion.png"
timeout 40 python3 -B r30e/gui_test.py "$apps" "$tmp/nav.png"
cmp r30e/preview.png "$tmp/nav.png"
timeout 40 python3 -B r30f/gui_test.py "$apps" "$tmp/prefs.png" "$tmp/compact.png"
cmp r30f/preview.png "$tmp/prefs.png"
cmp r30f/compact.png "$tmp/compact.png"
echo 'PASS R30-Q integrated kit, 169 records and 15 consumers. No XWayland promotion.'
