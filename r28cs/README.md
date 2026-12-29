# R28-CS — Reparented desktop window selection

The actual owner R28-CR attempt stopped at summary-launch with multiple
matching windows. A window manager can copy the title onto its frame. The
exact topology of the owner display is not yet observed. This external test runs the unchanged pinned
R28-BJ native session and recovery chain on an authorized display, using
Xlib/XTEST solely as test tooling. It runs both summary and profile, checks
exact serialized rows, native reports, authority identities and the existing
native origin recheck. The physical witness and production gates are
unchanged: the output does not have a self-attested owner manifest.

From the dedicated checkout on Ubuntu 26.04 x86-64, as the logged-in
desktop user (no sudo):

    python3 -B r28cs/desktop_test.py --run-local

Close any other Inventory Tally windows first. Leave the new test window
unobscured, do not touch the mouse or keyboard while the test runs. The
test temporarily moves the pointer, presses/releases Shift and clicks
the test window only. Each click checks the same selected native window. The selector requires
the pinned native WM_PROTOCOLS and WM_NORMAL_HINTS, and permits duplicate
titles only on the single ancestor chain of the deepest qualified client.
Independent matches fail closed. The test translates client coordinates
to root coordinates, including WM reparenting. After requesting pointer
motion, it releases the X server grab and waits up to one second for the
pointer to reach the requested coordinates. XWayland can defer applying
the motion until the grab is released. The test grabs the server again
and checks the same client, current geometry, exact pointer coordinates,
pointer hit and modifier state before clicking. It stops if the target
is obscured, moved or unavailable. Each grab is released in a finally block.

The existing R28-CQ local X11 authorization selection is used without
changing access policy or printing cookies. Evidence is private under
automated-desktop-* in the checkout, with an automated.json result.
Successful output is AUTOMATED_DESKTOP_PASS, with physical_witness=false,
gate_promoted=false and production=NOT_ACCEPTED. The test creates no
owner acceptance manifest and does not alter earlier packets. A failure
preserves available diagnostic artifacts. No automatic retry.

Fresh cloud replay passes both normal and reparented actual native sessions
on real authenticated private Xorg. Each reparented window is wrapped in
a real same-title parent frame, and an unrelated same-title window is
inserted and rejected before input. Pure selector cases cover copied
properties, missing fingerprint and independent duplicate refusal.

Cloud replay: python3 -B r28cs/test.py on a host with private Xorg
and XTEST support. The test creates a generated test-only authority
file and private TCP Xorg display; the target command separately uses
the owner's actual local filesystem display socket. The updated selector
and click checks completed both native modes on the Ubuntu 26.04
XWayland target. This is automated evidence only.
