# R30-C-LIVE — synchronous GTK input-signal verification

**Bounded regression PASS; R30-C remains OPEN.** This is external lab
verification of the already-delivered native component and consumer at
`f76ff13db8f48bdf37b80f14c3264839203493ae`, not a new runtime or a new
catalog entry. No compiler, assembler, or replacement native implementation
was used.

## Test and reproducibility

Run from the repository root on Linux x86-64:

```sh
/usr/bin/python3 -B r30next/test_gtk_live.py r30next/fixtures
python3 -B r30next/test_textinput.py r30next/fixtures
/usr/bin/python3 -B r30next/test_gtk.py r30next/fixtures
```

The new external test requires GTK 3 and PyGObject, ICU UText, Xorg with the
repository's dummy configuration, and permission to create a private
authenticated Xorg lab display. It verifies the exact pinned native callable
and CLI from the predecessor manifest:

| Artifact | SHA-256 |
|---|---|
| `r30next/fixtures/287.bin` | `6a8804aa8e226b2f20caf24a8d0d00e7a80ad40498604564e5188938a37068f0` |
| `r30next/fixtures/ime-edit` | `26ec0c40c4501110441c011b853db90ae353a5ea30004df1a79a733cf4d8ed5b` |
| `r30next/test_gtk_live.py` | `a145a9ffa2cb407ea3ed0f1748432898455314ec49787cad7369699d3d0be12b` |

The external harness maps the native callable RW and then RX. It invokes
the existing machine-code ABI synchronously within each real Gtk.IMContextSimple
preedit/commit callback and compares the complete 2,068-byte state with an
independent ICU extended-grapheme and Python state model. Each resulting
event stream is replayed through the actual pinned native ELF and its
complete output must equal the corresponding live state byte for byte.

The eight groups cover English combining marks, Bengali conjunct and vowel
signs, hexadecimal input cancellation via Escape, replacement with both
selection orientations, whole-cluster backward and forward deletion, GTK
reset with active preedit and selection, independent window contexts and
selection replacement while preedit is pending, and two exact CLI replays.
Callback exceptions are explicitly rethrown rather than silently lost in
PyGObject's callback dispatch.

## Fresh observed results

Environment: x86-64 Debian 13 (trixie), GTK 3.24, ICU 76, authenticated
private Xorg. The unmodified predecessor test independently passed 4,000
ICU-aligned transitions and 40 native stream replays. The predecessor GTK
test also independently passed 17 real GTK signals.

The new suite completed three fresh processes; each passed eight scenario
groups, 94 actual GTK signals (19 commit and 75 preedit-changed), 101
synchronous native transitions and two byte-exact CLI replays. The
following local timing measurements include Python ctypes/timer overhead,
are not runtime throughput or comparative performance claims, and are not
combined with the predecessor acceptance count:

| Fresh run | Median invocation (ns) | p95 (ns) | Maximum (ns) |
|---|---:|---:|---:|
| 1 | 1,722 | 2,794 | 56,784 |
| 2 | 1,913 | 3,015 | 19,689 |
| 3 | 1,853 | 4,186 | 30,305 |

## What is still not accepted

These are actual Gtk.IMContextSimple signals on actual Xorg windows, but
the key events are synthetic Gdk objects and the test adapter is external
Python verification tooling. No production native desktop IME client is
delivered. The lab does not prove system input-engine selection,
IBus/Fcitx interoperability, physical keyboard input, actual compositor
text-input/clipboard workflows, broader English/Bengali native shaping, or
visual bidi editing. No third-language feature is required by this check.
The pinned XWayland/desktop gate is separately unresolved; no XWayland or
IBus daemon executable was present in the inspected environment.

The expanded SDK acceptance count remains unchanged; do not promote either
R30-B or R30-C from this text regression alone. OS development remains out
of scope.
