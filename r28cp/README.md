# R28-CP — Owner-local row-level desktop rehearsal

External diagnostic only, not the DBES runtime or an acceptance collector.
The prior physical summary mismatch established incorrect aggregate values,
not the user's action sequence. Here the already-reviewed R28-AI bundle
publisher captures the exact exports from one native session; the exact
native bundle inspector independently validates its framed receipt, source,
and proof before Python displays row-by-row differences. Rehearsal does
not demonstrate physical witness, independent review, accessibility, durable
power-loss behavior, or production acceptance.

From the current Project-Zero checkout, first print the instructions (no
window or output directory is created by this command):

```sh
python3 -B r28cp/rehearse.py
```

On the authorized physical Ubuntu 26.04 x86-64 desktop, open the actual
rehearsal only when ready to follow the displayed steps:

```sh
python3 -B r28cp/rehearse.py --interactive
```

The absolute private packet path is printed before and after the run; no
shell variable or automatic retry is needed. Read rehearsal.json in that
directory. A valid summary.bundle records only the deliberately exported
rows, not intermediate clicks. No upload, cookie disclosure, elevated
permissions, alternate-session search or authorization change. A nonzero
native publication result is unqualified even if a file remains. The
summary-only rehearsal cannot substitute for R28-AC-FIX receipts or
R28-BJ/BK/BL owner/reviewer acceptance. Once rehearsal is exact, follow
[r28co's unchanged external obligations](../r28co/OWNER.md).

Exit 0 = exact rehearsal (or instructions-only); exit 1 = mismatch or
failed launched native workflow; exit 3 = blocked preflight/authority.
Even the exact rehearsal sets physical_witness=false and acceptance=false.

Cloud verification: two actual sealed native publisher runs with a
deterministic protocol peer, seven native-validated diagnostic fixtures
including 3,120 rows, six corrupt/wrong-mode refusals, sealed image checks.
No fresh real Xorg or physical session in CP. Prior CO matrix unchanged.
Replay `./r28cp/verify.sh`; strict production exit 3.
