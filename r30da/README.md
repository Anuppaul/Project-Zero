# R30-D-A — Native reusable control state and painting

Bounded Linux x86-64 lab candidate. Literal instruction bytes in `build.py` and `window.py`; Python packs data, fixes relative displacements, submits native SDK requests and runs independent tests only. No compiler, assembler or Python runtime in the delivered executable. Previous 114 catalog records are unchanged; 116 records now (20 frozen, 85 additional RX, 11 R).

## ABI

209 (`state(records,count,event,out,capacity)`): array of little-endian 32-byte records: eight u32 fields `kind,flags,x,y,w,h,value,aux`. Kinds 0 passive label bounds, 1 button, 2 checkbox, 3 radio, 4 toggle, 5 slider, 6 progress, 7 card. Flags disabled=1, focused=2, captured=4. Up to 64 records; positive rectangles inside 1024x1024, boolean controls 0/1, radio group nonzero and at most one selected, slider/progress maximum positive and value within maximum, unused value/aux zero. Disabled/passive cannot hold focus or capture; at most one of each; capture implies focus.

Event is three u32 fields `(type,a,b)`: 0 validate, 1 pointer down, 2 up, 3 move (a,b coordinates 0..65535), 4 key (a=1 Tab, 2 BackTab, 3 Enter, 4 Space, 5 Left, 6 Right, 7 Home, 8 End; b=0), 5 cancel. Unused fields zero. Topmost interactive rectangle receives hits (disabled occludes; passive transparent). Down focuses and captures, up activates same hit or updates captured slider, move updates captured slider, cancel releases capture. Tab cycles enabled controls; keyboard activation and slider adjustments ignore keys while captured. Radio selection is exclusive per group. Slider clamps endpoints; floor interpolation over width-1, one-pixel width gives zero. Action return zero, 0x10000|(index+1) for button, 0x20000|(index+1) for value change. Invalid -22, insufficient capacity -28; null out and zero capacity validates and returns action without writing. Staged output supports input/output aliasing. Caller supplies valid mapped spans; this is not a pointer-authority validator.

210 (`paint(pixels,pixel_count,records,widget_count,W,H)`): tightly packed RGBX initialized canvas, 1..1024 each axis, exact pixel count, validates all state and rectangle bounds and snapshots records before drawing. Returns the widget count on success and -22 on invalid input. The [ID 210 replay](../r30s/test_widgets.py) checks this against the original native payload. Native rounded raster ID118 reused. Fixed cream/mauve/blue palette, rounded controls, focus/capture/disabled colors, boolean selected markers, slider/progress fill, card background. Passive label bounds do not draw text. No advanced theme, text labels, slider thumb or chart rendering claimed.

`fixtures/widget-demo`: real statically linked native offscreen event-to-frame consumer, fixed 320x200 scene. stdin is zero to 64 packed events; stdout exactly 256000 RGBX bytes on success, rejects malformed inputs. `preview.png` is an illustrative conversion of a native frame (external Python image conversion, not runtime).

## Reproduction

From repo root: `sh r30da/verify.sh`. Exact source and artifact checksums, full prior regression, byte-identical rebuild and independent event/pixel oracle tests.

## Scope

English/Bengali bounded text components remain intact; no further Arabic-specific expansion in this GUI milestone. Full text support is not certified. R30-D remains open: labels/text entry, chart/graph, live event/presentation binding and acceptance; later widget, layout, scheduler and effects gates remain open. No physical or production gate promotion.
