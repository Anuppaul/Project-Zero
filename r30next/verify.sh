#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PYTHONOPTIMIZE
sha256sum -c r30next/SHA256SUMS
sh r30gk/verify.sh
tmp=$(mktemp -d "$PWD/.r30next.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
python3 -B r30next/build.py "$tmp/new"
diff -qr r30next/fixtures "$tmp/new"
python3 -B r30next/release.py build "$tmp/new" "$tmp/dist"
diff -qr r30next/dist "$tmp/dist"
kit=project-zero-expanded-r30n-lab-linux-x86_64
tar -xzf "$tmp/dist/$kit.tar.gz" -C "$tmp"
python3 -B r30next/release.py check "$tmp/$kit"
apps="$tmp/$kit/examples"
for group in database workers media display textinput
do
    timeout 75 python3 -B "r30next/test_$group.py" "$apps"
done
timeout 20 /usr/bin/python3 -B r30next/test_gtk.py "$apps"
timeout 30 python3 -B r30next/test_card.py "$apps" "$tmp/ime.png"
cmp r30next/ime.png "$tmp/ime.png"
timeout 30 python3 -B r30gk/test.py "$apps" "$tmp/paint-check.png"
cmp r30gk/paint.png "$tmp/paint-check.png"
timeout 30 python3 -B r30gk/network_test.py "$apps"
timeout 30 python3 -B r30gk/gui_test.py "$apps" "$tmp/motion-check.png"
cmp r30gk/motion.png "$tmp/motion-check.png"
timeout 30 python3 -B r30e/gui_test.py "$apps" "$tmp/nav.png"
cmp r30e/preview.png "$tmp/nav.png"
timeout 35 python3 -B r30f/gui_test.py "$apps" "$tmp/prefs.png" "$tmp/compact.png"
cmp r30f/preview.png "$tmp/prefs.png"
cmp r30f/compact.png "$tmp/compact.png"
echo 'PASS integrated kit, 13 extracted native consumers and 168 records'
