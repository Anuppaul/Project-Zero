#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256SUMS
python3 verify.py
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp board.ui row.ui style.css gui.sh books-test.sh todo reference.c "$work"
cat board.core todo.pz8 | ./zero-export > "$work/todo.export"
cmp todo "$work/todo.export"
python3 lab.py update books.json todo books.delta > "$work/books.export"
chmod 700 "$work"/{todo,todo.export,books.export}
cd "$work"
if [[ -n "${LIBS:-}" ]]; then
 gcc -Os -s $CFLAGS reference.c -o reference $LIBS
else
 gcc -Os -s reference.c -o reference $(pkg-config --cflags --libs gtk+-3.0)
fi
for arm in todo reference todo.export; do
 xvfb-run -a -s '-screen 0 1200x850x24' timeout 90 bash gui.sh "$arm"
done
xvfb-run -a -s '-screen 0 1200x850x24' timeout 60 bash books-test.sh
