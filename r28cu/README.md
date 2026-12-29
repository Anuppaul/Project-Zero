# R28-CU — Inventory Tally AT-SPI controls

The accessible launcher exposes the native Inventory Tally window as an AT-SPI application with three live counters, nine named buttons, and export status. It provides button actions, bulk adjustment, focus and state events, bounds, and hit testing. The launcher uses the desktop's existing AT-SPI service and authorized local X11 connection.

```sh
python3 -B r28cu/bridge.py | tee inventory-exports.csv
```

Run from the Ubuntu desktop as its logged-in user. The launcher needs system Python with PyGObject, GLib, Gio and the Atspi introspection typelib, libX11, and `xauth`. Exported CSV goes to the explicitly supplied pipe. The native window keeps its keyboard and pointer controls. For native summary and profile bundles with the accessible desktop, use the [R28-CV DBES launcher](../r28cv/README.md).

## Native boundary

The v8 image adds literal x86-64 instructions to the R28-W layout. Descriptors 0, 1 and 3 retain the X11 cookie, CSV output and X11 stream roles. The launcher additionally grants one end of a private connected Unix `SOCK_SEQPACKET` pair as descriptor 4. The native side sends fixed-size state snapshots and accepts only fixed single-byte action or focus commands. Native actions share the existing tally, reset, export, and close logic. The adapter serves the accessible tree over the desktop's AT-SPI bus. No global input injection is needed.

The native application and CSV logic are in the static ELF. The optional host adapter uses the system desktop libraries above, with Xlib limited to querying the owned window's geometry. The AT-SPI bus uses the desktop session's normal permissions. The native image is verified and sealed by the launcher before execution.

## Ubuntu 26.04 XWayland replay

```sh
python3 -B r28cu/test_target.py
```

The automated test uses libatspi against the real session registry. It discovers the tree, verifies focus and live-value events, checks bounds and hit testing, invokes native button actions, checks all three exact CSV rows, and confirms that close unregisters the application. The operator also exercised the keyboard workflow with Orca on this desktop. [Operator results](../r28cv/orca-observation.json)

Rebuild with `python3 -B r28cu/layout.py /tmp/inventory-tally.elf`, compare against the published ELF, and verify `SHA256SUMS` from `r28cu/`.

[AT-SPI interfaces](https://github.com/GNOME/at-spi2-core/tree/main/xml)
