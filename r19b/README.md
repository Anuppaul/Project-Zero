# R19-B · Resources for Linux x86-64

[Results](../research/R19-B.md) · [Native events](events.z) · [GTK layout changes](layout.sed) · [Summary](production/summary.txt)

From the repository root, use an x86-64 Linux desktop with GTK 3, SQLite 3 and glibc as for R18.

```sh
sha256sum -c r19b/SHA256SUMS
bash r19b/build.sh | cmp - r19b/resources
./r19b/resources
```

The new instructions are literal machine bytes. The R11 resolver places references. The shell orders fragments, inserts the page-switch call and applies the GTK XML properties. No application compiler or assembler is used. Offset S+0x29 holds the edit counter in the pending word cleared by .ED. S+0x2c holds the cancellable source ID. .jC uses the view index at S+0x50 and checks initialization at S+0x54 before tail-calling the active filter.

## Replay

```sh
python3 r19b/check.py r19b/pilot | diff -u r19b/pilot/summary.csv -
python3 r19b/check.py r19b/run | diff -u r19b/run/summary.csv -
python3 r19b/summary.py | diff -u r19b/production/summary.txt -
```

Use a dedicated unscaled X11 test display, isolated HOME and XDG_DATA_HOME, Python 3 with assertions enabled, xdotool, ImageMagick import, Tesseract English and libX11. Allow room for 268 extra workers. The scripts take keyboard focus. The paint observer expects 24-bit Xvfb with 32-bit pixel storage. Use fresh directories.

```sh
python3 r19b/run.py r19b/local-probe probe
python3 r19b/check.py r19b/local-probe
python3 r19b/run.py r19b/local-production
python3 r19b/ui.py
bash r19b/pause.sh
python3 r19b/paint.py
```

Probe data follows [R19-A](../research/R19.md). Only production/windows.csv contains uninstrumented CPU observations. The initial instrumented pilot used pilot/events.z and unmodified r13/pages.z. Its data is retained separately. Test automation, observation and analysis are external to the application.
