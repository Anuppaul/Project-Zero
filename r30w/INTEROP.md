# R30-W independent environment and toolkit-free interoperability review

## Actual observations

Run `/usr/bin/python3 -B r30w/preflight.py`. The captured preflight.json is
from the authorized x86-64 Debian 13 executor, not a deployment receipt.
Exit 2 means BLOCKED, with acceptance NOT_RUN. Ordinary AF_UNIX stream and
datagram creation fail EPERM; an inherited anonymous Unix socketpair can be
created, which is not a named Wayland or D-Bus transport. TCP sockets are
available and existing private Xorg lab tests may remain valid. A new normal
D-Bus session actually exited 127. Package-manager simulation exited 100
without installing anything; no package cache/index or installed XWayland,
Wayland compositor, IBus or Fcitx service executable was found.

Actual library loading and symbol resolution establishes availability of
libX11.so.6, libgio-2.0.so.0 and libdbus-1.so.3 for machine-code host calls.
It does not establish live IBus service connectivity. libibus-1.0.so.5 was
unavailable. Qt IBus client plugin/icon files are no evidence of a daemon;
GTK Wayland/XIM modules are no evidence of IBus. No alternate authorized
executor exposing a Linux desktop session was discovered; the GitHub
connector offers workflow evidence/reruns, not arbitrary remote shell
execution, and publishing uses [skip ci]. No network policy bypass,
privilege escalation, synthetic daemon acceptance or external workflow
execution was attempted.

## Native X11 frontend path

The installed X11 API can handle connection, window, event dispatch and
presentation without GTK or Pango. A native x86-64 host may use
XOpenDisplay, XCreateSimpleWindow, XSelectInput, XMapWindow, XCreateGC,
XCreateImage and XPutImage. Query/validate actual visual depth, byte order,
pixel channel masks and stride instead of assuming any display. Ownership
of image storage and XDestroyImage must agree. A normal X11 window can run
under either Xorg or XWayland; runtime identity must still be verified.

For a toolkit-free XIM frontend:
- establish UTF-8 locale and XSetLocaleModifiers; XOpenIM must succeed;
- query XNQueryInputStyle and choose an advertised style. XCreateIC only
  with parameters that style supports, XNClientWindow/XNFocusWindow;
  include XNFilterEvents in the event mask using XGetICValues;
- use XSetICFocus/XUnsetICFocus; XFilterEvent precedes handling each event,
  including KeyRelease; use Xutf8LookupString for an unfiltered KeyPress;
  obey XBufferOverflow and XLookupNone/Chars/KeySym/Both;
- for inline preedit, choose XIMPreeditCallbacks only when supported and
  implement start/done/draw/caret callbacks. Draw may provide multibyte or
  wide-character data, partial replacements and feedback-only updates.
  Character offsets must be translated to the native UTF-8 state carefully;
  stage and validate before changing state. For positional preedit, use
  XNSpotLocation only in supported styles, translating the native caret.
- Xutf8ResetIC has a returned string with an ownership contract; handle
  reset according to the chosen application policy, then free it.
  Destroy the IC, close the IM; handle IM disappearance/reinstantiation.
- ICCCM CLIPBOARD requires ownership, TARGETS negotiation, UTF8_STRING
  and property conversion, SelectionRequest and SelectionNotify matching,
  SelectionClear, request cancellation on edit epoch, bounded input, and
  INCR support or explicit refusal. Do not accept unsolicited property
  changes as the current clipboard transaction.

Local XIM compose acceptance can establish physical-key English/Bengali
commit interoperability with Xlib on real Xorg. That cannot establish real
IBus preedit, surrounding text, Fcitx or XWayland.

## Direct IBus path without GTK

On an owner environment containing libibus, the simpler toolkit-free path is
the official client API, dynamically linked with libgobject and GLib:
`ibus_init`, `ibus_bus_new`, `ibus_bus_is_connected`,
`ibus_bus_create_input_context`, `ibus_input_context_set_capabilities`,
`ibus_input_context_focus_in/out`, `ibus_input_context_reset`,
`ibus_input_context_set_cursor_location`,
`ibus_input_context_process_key_event`,
`ibus_input_context_set_surrounding_text`,
`ibus_input_context_needs_surrounding_text`, and IBusText creation/access.
The native X11 dispatch can multiplex XConnectionNumber and GLib main
context; preserve event order and object lifetimes. For X11 key events,
derive keyval from XKB/Xlib and use hardware keycode minus eight
(the upstream client follows this conversion); include release state for
KeyRelease. Only process a key locally when the IBus reply reports unhandled.
A forwarded key must not be recursively offered back to IBus. Handle
disconnection and verify the active engine; do not silently claim IBus while
falling back to local XIM.

Register commit-text, update-preedit-text, show/hide-preedit-text,
forward-key-event and delete-surrounding-text signals. Handle visibility
and focus/reset rules distinctly from commit. Committed UTF-8 and native
preedit are separate state; IBus positions and deletion lengths are in
characters, not UTF-8 byte positions, and must be converted against the
correct stable source revision. Candidate position in root/window
coordinates must use the exact native caret including soft-wrap affinity,
scroll and window-coordinate translation. Advertise only capabilities
actually implemented; let the IBus panel own lookup/popup candidates if
the client does not implement their full presentation. Re-send surrounding
text on engine demand/selection changes. Unref objects at defined lifetimes.
A GTK-free libibus path still needs the real authorized daemon and engine.

A second option is direct GDBus IPC using the available GIO library. Use
the authorized same-user IBus bus address (not blindly the session bus,
not a guessed socket), authenticated connection and peer checks.
The root IBus service creates the input context (s)->(o).
Methods on the returned context include:
- ProcessKeyEvent (uuu)->(b)
- SetCapabilities (u), SetCursorLocation (iiii)
- FocusIn, FocusOut, Reset
- SetSurroundingText (vuu)
- signals CommitText (v), UpdatePreeditText (vub), variant with mode (vubu),
  Show/HidePreeditText, ForwardKeyEvent (uuu).
The serializable text variant must be constructed and checked according to
the exact installed IBus protocol version; it contains IBus object metadata
and text/attributes, not merely a raw D-Bus string. Inspect actual
InputContext introspection and verify DeleteSurroundingText and surrounding
request signals on the direct service (the reduced Portal XML is not the
complete unrestricted bus). Use finite call timeouts, explicit error and
disconnect recovery, verified signal sender/path/interface, GVariant
type/count checks, and avoid reentrancy/late-reply state corruption.
GIO symbol resolution alone is insufficient for service-level acceptance.
Given missing IBus here, do not claim a direct IPC implementation proven
against a synthetic service. A separate Fcitx5 client/service is required;
IBus protocol compatibility does not establish Fcitx compatibility.

Sources checked (upstream):
- X.Org, Xlib C-language interface, input methods/event filtering:
  https://xorg.freedesktop.org/archive/current/doc/libX11/libX11/libX11.html
- IBusInputContext official API, character semantics and signals:
  https://ibus.github.io/docs/ibus-1.5/IBusInputContext.html
- Upstream IBus portal InputContext method/signal signatures, limited portal:
  https://github.com/ibus/ibus/blob/main/portal/org.freedesktop.IBus.Portal.xml
- Upstream IBus GTK client, keycode conversion/process ordering:
  https://github.com/ibus/ibus/blob/main/client/gtk2/ibusimcontext.c

## Owner-run acceptance plan (not run)

1. On authorized x86-64 owner Linux desktop, confirm installed real
   compositor, XWayland, IBus/Fcitx service and actual English + Bengali
   engines; select the engine explicitly. Re-run the read-only preflight.
2. Start a private authenticated rootful XWayland child on the owner's
   named Wayland compositor, with distinct authority and X display; verify
   same-UID Wayland and X11 peer credentials and actual XWayland executable.
   Existing r30t/owner_xwayland.py illustrates the isolated proof; adapt to
   the specific native host, not a stale binary.
3. For XIM route, verify selected input style/backend and real IBus bridge
   XIM server if supported. For direct IBus route, prove the actual service
   peer/executable and context engine, log only metadata (no bus address,
   cookie, private text or PID). Verify fallback is disabled for gate run.
4. Send XTEST only to the isolated X root after verifying focus on the
   target app. English physical-key commit, then chosen Bengali
   transliteration ASCII-key sequence: observe a distinct nonempty
   uncommitted Bengali preedit, correctly placed candidate/caret, cancel
   without commit, start again and commit exact বাংলা. Do not use Unicode
   injection or clipboard paste to substitute for these key tests.
5. Verify independent clipboard ownership and exact mixed UTF-8, selection
   replacement, deletion/required surrounding-text requests and cursor
   position after layout wrapping and scroll. Use a real engine whose
   observed behavior exercises those signals; absent signals are untested,
   not passed. Verify focus transitions, reset, disconnect/reconnect,
   overflow/stale session refusal. Keep actual evidence per engine.
6. For Fcitx5 repeat independently over its own actual backend and engine;
   verify peer, preedit, commit, reset and surrounding semantics. Do not
   conflate Xorg+XIM, rootful XWayland+IBus, rootless XWayland and native
   Wayland profiles; each result is scoped to the real tested path.
7. Independent receipt includes executable/catalog SHA-256, compositor and
   daemon/engine versions, per-assertion pass/fail/not-run, exit status,
   pixel/state assertions and redacted receipts. Destroy only test-owned
   windows/processes. Do not terminate or reconfigure the owner's daemon.
   Missing required evidence means BLOCKED/NOT_RUN, never acceptance.
