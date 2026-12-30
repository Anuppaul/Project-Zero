# R30-L through N and two desktop integration checks

**12 of 14 bounded lab gates verified.** The expanded candidate contains 154 executable and 14 read-only entries. The [five profiles](../r30next/) add 16 literal x86-64 routines and six native consumers to the 152-record R30-K base.

| Scope | Observed evidence | Decision |
|---|---|---|
| [R30-L database](../r30next/database.md) | 1,538 indexed lookups, 800 model transactions, 320 corruptions, contention, SIGXFSZ interruption and restart, previous-generation fallback and a full 1,024-record store | Pass in a private local directory |
| [R30-M concurrency](../r30next/workers.md) | 20,000 queue transitions, 8,192 contended jobs, 64 two-worker launches with normal and cancelled runs, seven malformed requests | Pass for bounded Linux processes |
| [R30-N multimedia](../r30next/media.md) | FFmpeg matched decoded pixels and audio samples, 25 video frames, eight WAV profiles, 522 changed header or chunk fields, four maximum-size round trips | Pass for the file and pipe codecs and integrated lab kit |
| [R30-B Wayland](../r30next/display.md) | Real libwayland-server dispatch, shared FD transfer, 22,272 pixels over three frames, resize, redraw, teardown and six protocol or disconnect refusals | Native core surface passes. XWayland remains open |
| [R30-C input](../r30next/textinput.md) | ICU 76 matched 4,000 transitions and 40 native replays. GTK 3 produced 17 signals. The external adapter replayed Aকি with cancellation and deleted কি in one operation. The native renderer and BMP encoder reproduced both committed and pending lines | English and Bengali composition passes. Broader shaping, visual bidi editing and desktop interoperability remain open |

## Integrated verification

The [kit](../r30next/dist/project-zero-expanded-r30n-lab-linux-x86_64.tar.gz) contains 69 files. SHA-256 is `e84bdf9e6bb3bc8afe10ab25309d88209f2b5f94a7eaf6777e4c64a2f7c33e2e`. The 2,848,580-byte [catalog](../r30next/fixtures/expanded.pzc) has SHA-256 `533a583a96b2ddd9c1ad4db712ab8097c08befaa50ce3d0955ed6332b384b02d`.

The [suite](../r30next/verify.sh) rebuilt and compared the archive, extracted it to a fresh directory, checked the internal manifest and linked all 13 examples through the extracted selector. All matched their ELF fixtures and passed native Core inspection. A wrong catalog pin, truncated request and altered catalog were rejected. The extracted applications passed their execution tests, including previous input, navigation, accessibility and network checks. The release carries the existing tool and license notices.

The local environment had no XWayland executable. The package index fetch failed, so there is no owner desktop or XWayland result. GTK IMContextSimple was an external input source for the test. A compositor shell role, interactive system IME front end, physical audio/video devices, physical power loss and production readiness were outside the run.
