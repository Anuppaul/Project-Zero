# R30-U · native composition renderer and live pane

[Research](../research/R30-U.md) · [ABI](render.md) · [Audit](audit/AUDIT.md) · [IBus desktop qualification](ibus.md).

The native ID 294 raster consumes ID 293 composition output and paints English/Bengali glyphs, selection, underline and caret. The new `ime-native-pane` application displays these exact pixels next to the existing editing surface, using Cairo only for presentation. The upper editor retains Pango geometry. The lower viewport is bounded, not scrollable; it clears with an explicit status on refusal and does not lose text.

[Lab kit](dist/project-zero-expanded-r30u-lab-linux-x86_64.tar.gz), 2,952,553 bytes, SHA-256 `d5d5716db5b7e58e4a669c8c443909ebdd939db8a75324b86d33579f7d800380`.

Run `sh r30u/verify.sh` from the repository. Host requires GTK3 and Cairo in addition to the previous GTK editor libraries. The verification suite requires the pinned prior artifacts, Xorg and external test dependencies.

## Open owner tests

Run from an authorized Ubuntu Wayland desktop (not via sudo):

    python3 -B r30t/owner_xwayland.py --run --output xwayland-receipt.json

Then run the [IBus profile](ibus.md) with a verified installed Bengali transliteration engine and actual input sequence. The new preview and existing local GTK/XIM are verified on private Xorg; external IBus and actual XWayland are not certified in this cloud. Rootless and native Wayland input interoperability are not inferred. Both acceptance gates remain open.
