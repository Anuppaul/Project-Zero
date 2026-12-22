# PZ3 desktop verification · 2026-12-22

Debian 13 x86-64, GTK 3, GtkSourceView 4, Xvfb at 1200×850, xdotool, memory GSettings backend and a temporary home. Both test processes exited successfully. [Raw output](results.txt) contains 20 passing checks. A separate [Ubuntu 26.04 desktop run](../experiments/PZ-003.md#ubuntu-2604-desktop) verified installation, 14 checksums, launch and bilingual rendering. The full suite and Wayland behavior remain unverified on Ubuntu.

| Scenario | Observed result |
|---|---|
| Open and Save As | Direct typing worked with no Ctrl+L. A path with a space produced a byte-identical UTF-8 copy. Three more copy/open cycles passed. |
| GTK warning regression | The old native chooser warning was intermittent. PZ3 now uses a reusable GTK path dialog. Both suites ran with G_DEBUG=fatal-warnings and empty editor stderr. |
| Cancel, decline, accept | Cancel kept the active path. Decline preserved existing bytes. Accept wrote the edited document. |
| Invalid paths | Missing input, invalid UTF-8 and NUL input left the active file intact. Failed Save As retained the text and path. |
| Editing | Clipboard, literal Find, Replace, Replace all, Undo, Redo and history reset checked against file contents. |
| Tab safety | Cancelled exit with a dirty background tab and verified its contents. |
| Recovery | Three independent drafts survived two consecutive forced process terminations. Recovered documents were edited, saved to fresh paths and compared byte for byte. Snapshots cleared after save. |
| Appearance | Font picker, zoom, theme and line toggles exercised without GTK warnings. Appearance checks are smoke tests, without pixel assertions. |
| Reproducibility | Decoding pz3.hex with GNU basenc reproduced the executable exactly. |

![Light mode](light.png)

## Repeat

Use a disposable X11 display without a window manager. Tests inject keyboard and mouse events, assume an English GTK layout at 1× scale and use fixed screen coordinates. Install Xvfb, xauth, xdotool and ImageMagick in addition to the editor dependencies. Run from pz3 with a fresh display for each suite.

    xvfb-run -a -s "-screen 0 1200x850x24" bash test-gui.sh
    xvfb-run -a -s "-screen 0 1200x850x24" bash test-extra.sh

The recorded run used isolated TCP Xvfb displays because Unix display sockets were unavailable. The screenshot fixture was field-notes.txt with the word draft selected. The test fixture was example.txt. No hosted workflow was used.
