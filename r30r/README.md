# R30-R · English and Bengali visual editing

[Linux x86-64 lab archive](dist/project-zero-expanded-r30r-lab-linux-x86_64.tar.gz) · [Use the window](KIT.md) · [Visual editing ABI](input.md) · [Component audit](audit/AUDIT.md) · [Results](../research/R30-R.md)

![English and Bengali text with a separately drawn caret on authenticated Xorg](preview.png)

The [window executable](ime-visual) ships as `examples/ime-window` in the archive. Left and Right move in visual order. Hold Shift to extend a selection. Up and Down follow the visible lines and preserve the desired column across short lines. Click, Shift-click or drag to select text. Enter inserts a line break. Use Ctrl+A, C, X and V for selection and clipboard operations. Ctrl+Q closes the window. Copy text elsewhere before closing. The editor holds 1,024 UTF-8 bytes of committed text plus 1,024 bytes of preedit in memory.

## Run the verified archive

On an authorized Linux x86-64 desktop with GTK 3.24, Pango 1.50 or later, GLib, GDK, GObject, glibc and a Bengali font, run from the repository root.

```sh
kit=project-zero-expanded-r30r-lab-linux-x86_64
echo "0a2623b0507af06c6f7141d0f77c434abf93a75d7bd55af1faa1d50005ce5a1c  r30r/dist/$kit.tar.gz" | sha256sum -c - &&
dest=$(mktemp -d) &&
tar -xzf "r30r/dist/$kit.tar.gz" -C "$dest" &&
(cd "$dest/$kit" && sha256sum --quiet -c SHA256SUMS && ./examples/ime-window)
```

The 170-record [catalog](expanded.pzc) adds [ID 289](visual.py). The [desktop callbacks](window.py) and [geometry handlers](geometry.py) are literal x86-64 bytes with external layout and relocation tooling. ID 288 remains the authority for cluster boundaries. The UI uses host Pango to shape text and propose cursor positions. The desktop ELF has its own host checks. The 14 static programs remain byte-identical. The kit includes no Python or build tools beyond the native SDK selector and Core tools.

## Reproduce the checks

Run `STRICT_PIXELS=1 sh r30r/verify.sh` from a complete repository on the reference lab stack. The [runner](verify.sh) checks the [manifest](SHA256SUMS), reproduces all new binaries and the archive, extracts clean packages, compares the [component inventory](audit/components.tsv), relinks the 14 static examples, checks all 170 record selections and refusals and exercises the actual GTK window. It also runs the R30-B Xorg test, the headless Wayland protocol test and the full R30-Q regression suite. [Captured run](verification.log) · [Independent movement oracle](test_move.py) · [XTEST and cross-toolkit tests](test_visual.py) · [XIM test](test_xim.py) · [Paired benchmark](benchmark.py).

Use [R30-Q's test prerequisites](../r30q/) plus Python Tk, GTK's XIM module, local Xlib Compose support and readable process maps for the launched window. The recorded lab used Debian 13 x86-64, GTK 3.24, Pango 1.56.3, ICU 76, Tk 8.6 and Noto Sans Bengali. Xorg runs on disposable authenticated displays. The captured coordinates and baseline regression depend on the reference fonts, metrics and host versions. Without STRICT_PIXELS the new and previous desktop image comparisons allow a host-dependent mismatch. The visual geometry checks and six earlier image comparisons remain strict.

Full SDK acceptance is still **12/14 bounded gates**. Real XWayland and broader native shaping and input-method integration need separate evidence. See the [gate ledger](../research/SDK-EXPANSION.md).
