# External IBus interoperability acceptance profile

This is an external verification harness, not SDK runtime code or an acceptance receipt. It targets the pinned direct-machine-code R30-R GTK editor `r30r/ime-visual` (R30-T `ime-display` is a binary state/shape client, not a GTK application). It requires a live authorized Linux x86-64 Wayland desktop (e.g. an Ubuntu session), Xwayland, independent Xlib/Xtst utilities, GTK3 and IBus daemon and GI introspection. Python is for external test tooling only. Nothing starts, stops, installs, or configures the owner's IBus daemon. The operator manually chooses installed engines; their selected engine must exactly match the profile. The harness itself creates and stops only its own authenticated rootful Xwayland child and native test process.

Preflight (noninteractive, checkpoints only):

    /usr/bin/python3 -B r30u/owner_ibus.py r30r/ime-visual

For the authorized test, choose an installed Bengali IBus transliteration engine and determine a lowercase ASCII keystroke sequence whose **uncommitted** preedit contains Bengali text, whose Escape cancels without committing, and whose Return (or Space) commits exactly `বাংলা`. No direct Unicode injection or paste is accepted. Engine-specific mappings vary; there is deliberately no guessed default sequence. Select the English and Bengali engines when prompted on the active owner's desktop. Substitute the verified installed Bengali engine ID and its actual keystroke sequence into this command (do not include the angle brackets):

    /usr/bin/python3 -B r30u/owner_ibus.py r30r/ime-visual --run \
      --english-engine xkb:us::eng --bengali-engine ENGINE_ID \
      --preedit-keys ASCII_KEYS --commit-key Return --output ibus-receipt.json

The private X11 connection is peer-credential verified; the IBus connection uses the existing same-user daemon's own address and peer process identity (not a synthetic IME). GTK independent `Gtk.IMMulticontext` signal observations are required in both stages, with Bengali nonempty preedit, cancelled preedit, and exact commit. The separate native process must map `im-ibus.so`, show a rendering change during Bengali preedit, preserve English text after cancellation and produce exact mixed English/Bengali UTF-8 clipboard text after committed physical-key test sequences. Clipboard and XTEST operate on a private X root; no synthetic keys are sent to the owner's existing X server. Receipts omit cookie, socket path, owner PID and daemon address. The pass applies only to the explicitly tested IBus GTK3 X11/rootful Xwayland profile; native Wayland, rootless Xwayland, Fcitx5, other engines and broader desktop interoperability are not inferred.

Cloud preflight `ibus-preflight.json` returned BLOCKED (exit 2): Xwayland, IBus daemon/GI, authorized named Wayland session, ordinary Unix stream sockets unavailable. No live IBus path was executed. The actual independent private Xorg local XIM regression is captured in `xorg-xim-regression.log`; the R30-Q desktop integration on the same R30-R binary is captured separately in `xorg-desktop-regression.log`. Neither substitutes for external IBus acceptance.
