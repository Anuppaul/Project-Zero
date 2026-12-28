# R28-CR — Automated target desktop test

Several owner-reported manual attempts reached native publication, but their
export order/values differed. This external test runs the unchanged pinned
R28-BJ native session and recovery chain on an authorized display, using
Xlib/XTEST solely as test tooling. It runs both summary and profile, checks
exact serialized rows, native reports, authority identities and the existing
native origin recheck. The physical witness and production gates are
unchanged: the output does not have a self-attested owner manifest.

From the dedicated checkout on Ubuntu 26.04 x86-64, as the logged-in
desktop user (no sudo):

    python3 -B r28cr/desktop_test.py --run-local

Close any other Inventory Tally windows first. Leave the new test window
unobscured, do not touch the mouse or keyboard while the test runs. The
test temporarily moves the pointer, presses/releases Shift and clicks
the test window only. Each click checks a unique matching new window,
translates client coordinates to root coordinates (including WM reparenting),
and checks that the actual pointer resolves to that window with the server
grabbed. It stops if the window is obscured, pointer movement unsupported,
unexpected modifier/button active or XTEST unavailable. The server grab
is brief and released in a finally block. XWayland support depends on the
compositor; physical input is not certified.

The existing R28-CQ local X11 authorization selection is used without
changing access policy or printing cookies. Evidence is private under
automated-desktop-* in the checkout, with an automated.json result.
Successful output is AUTOMATED_DESKTOP_PASS, with physical_witness=false,
gate_promoted=false and production=NOT_ACCEPTED. The test creates no
owner acceptance manifest and does not alter earlier packets. A failure
preserves available diagnostic artifacts. No automatic retry.

Cloud replay: python3 -B r28cr/test.py on a host with private Xorg
and XTEST support. The test creates a generated test-only authority
file and private TCP Xorg display; the target command separately uses
the owner's actual local filesystem display socket. No actual target
automated result has been obtained yet.
