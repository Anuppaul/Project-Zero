# R30-C-A — Native keyboard editing and actual X11 clipboard

The R30-C candidate advances from 36 to 38 catalog entries; all 36 earlier
entries stay byte-identical. Two self-contained reusable machine-code
routines implement bounded text state transitions and keyboard command
mapping (3,447 bytes total, including embedded frozen routines).
The native SDK links a 97,608-byte editable X11 application with an R-only
font asset. Native window rendering includes title, creamy surface, selection,
caret and horizontal scrolling. Keyboard and clipboard protocol logic are
machine code, not Xlib or Python.

87,626 new checks/groups passed, including 20,000 state transitions, 14
refusals, 67,584 key/modifier mappings, 13 exact prior application rebuilds
and 15 actual authenticated Xorg groups. Independent full pixel oracles and
cross-client X11 CLIPBOARD reads/writes verify the actual native control.
External UTF-8 clipboard data is validated and bounded to 1,024 bytes.
Wrong type, malformed, oversized and refused transfers preserve the text.

See [ABI and limits](../r30ca/README.md), [component evidence](../r30ca/components.json),
[desktop evidence](../r30ca/gui.json), [actual Xorg capture](../r30ca/preview.png).
The complete prior R30-C/R30-B/R30-A verification chain is rerun. This
qualifies basic Latin keyboard input, scalar editing and ordinary bounded
X11 clipboard transfers, not all Unicode shaping, graphemes, bidi, IME,
full X11 selection interoperability or Wayland. R30-C remains open; the
expanded SDK gate count stays 1/14. No physical or production promotion.
