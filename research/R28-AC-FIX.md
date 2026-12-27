# R28-AC-FIX — owner collector correction and cloud workflow verification

**Local correction verified; R28-AC external acceptance remains BLOCKED.**
No native bytes, release archive, original frozen sources or prior gate
dispositions modified. The owner reported actual physical GUI launch, a
valid summary receipt reported by native inspector, and mismatch with the
required test values; no independently verified underlying receipt or
complete physical evidence pair. [Owner observations](../r28ac-fix/OWNER-OBSERVATION.md).

The old external collector regex handled one whitespace separator before
the cookie only. Actual xauth emits separated fields (including multiple
spaces). Revised external collector uses normalized 16-byte unique cookie
parsing, fails closed on malformed/ambiguous authorization, reuses frozen
native binary verification and descriptor bridge, identifies failure stage
and preserves bounded valid decoded numeric report/digest even on mismatch.
It never logs an authorization secret or gives new file/display authority.
Remote or unauthorized display remains denied. No change to native
application or acceptance expectation.

| Checks | Passing |
| --- | ---: |
| Parser and receipt/control-path diagnostics | 21 |
| Actual private TCP Xorg | 5 |
| **Correction tests** | **26** |

Actual xauth command and Xorg server, mouse and keyboard-only summary
workflow and keyboard-only profile returned the exact unchanged receipts.
Deliberately different action sequence reproduced the owner's reported
aggregate [0,5,0] as valid integrity but exact-report FAIL; no proof of why
the user's physical report differed. First Xorg test-harness attempt attempted
to check the painted focus ring after Close destroyed the window, yielding
BadDrawable; corrected external test to stop querying the closed window.
Fresh independent repeat passed, no frozen/native change needed.

Final verification ran correction tests and prior R28-AC diagnostic
including R28-AB 90 new-only groups; frozen evidence matched byte-for-byte.
Strict external mode intentionally exited 3, transcript SHA-256
e70a48bf49425c7bc7164d415fd178decdc56dfb48f73e86288f947ac189d90c.
No full recursive prior replay claimed here, full 2,993 supported groups
already verified at R28-AB; correction checks reported separately and no new
acceptance gate counted. Cloud private Xorg is not physical Wayland,
actual Codex thread, independent wheel integrity or production evidence.

[Collector](../r28ac-fix/owner_desktop.py) · [Reproduction](../r28ac-fix/README.md)
· [Parser tests](../r28ac-fix/parser-tests.txt) · [Xorg tests](../r28ac-fix/xorg-tests.txt)
· [Verification evidence](../r28ac-fix/verify.txt).

Owner opted for continued cloud work. No further interactive physical test
requested in this milestone. Retain external gate blockers rather than
asserting them closed. No OS or C comparison started.
