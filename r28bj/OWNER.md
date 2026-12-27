# Owner-local authorized session (Ubuntu 26.04 x86-64, 4 KiB pages)

Run as the physical desktop's ordinary logged-in user from the dedicated
Project Zero checkout, not with sudo, in a VM, via SSH or on another
user's session. This is a separate candidate packet, not a replacement
for the frozen R28-AB acceptance contract. An actual human witness is
required; never use --witness-physical for automated/lab activity.

From your checkout, after obtaining the reviewed R28-BJ commit:

```sh
sha256sum -c r28bj/SOURCE-SHA256SUMS
(cd r28bj && sha256sum -c SHA256SUMS)
python3 -B r28bj/owner_session.py preflight
```

Preflight reports only coarse platform fields and readiness, not display
name, raw xauth output, socket pathname or cookie. Readiness means
local socket shape, unique existing authorized cookie value, and exact
reviewed images can be admitted, not proof the server accepts the cookie.
If BLOCKED, stop; do not alter X access policy or run elevated. The
native publisher performs the actual connected display admission.

Only when ready and an actual physical owner is present:

```sh
umask 077
RUN="$PWD/owner-session-$(date +%Y%m%d-%H%M%S)"
mkdir -m 700 "$RUN"
python3 -B r28bj/owner_session.py challenge "$RUN/challenge.json"
python3 -B r28bj/owner_session.py collect "$RUN/challenge.json" "$RUN/packet" --interactive --witness-physical
```

For each summary and profile window, in sequence:
1. Click Received + once and Export: (1,0,0).
2. Click Packed + once, then focus must stay on Packed +; press
   Shift+Enter once (adds 10,000). Click Rejected + once, then Export:
   (1,10001,1).
3. Click Reset, then Export: (0,0,0).
4. Close the window. Do not export again. Keep the terminal open for
   native recovery; 180 seconds is the entire session deadline.

Inspect final status. Only SELF_ATTESTED_SESSION_PASS is eligible for
a candidate packet; BLOCKED/FAIL must stay blocked/failed. No guessing
the intended rows, editing bytes, or reusing an existing packet.
Original files may exist on failure; retain them privately.
If a failure occurs after partial final metadata creation, the collector
exit is authoritative for that run and a valid manifest is not assumed.

```sh
python3 -B r28bj/owner_session.py verify "$RUN/challenge.json" "$RUN/packet"
python3 -B r28bj/owner_session.py verify "$RUN/challenge.json" "$RUN/packet" --require-acceptance
```

Second command intentionally returns **3** even if origin verification
succeeds. No automatic promotion. Reviewers keep the independent challenge;
after copying bytes with private modes, use --portable if originating inode
identities are unavailable. The packet contains unkeyed directory device/
inode numbers and synthetic UI test counter rows, not a hardware ID,
cookie, Xauthority, host name, user name, or private display path.
Review before sharing; no upload is performed. Independent human,
hardware/session, accessibility, provenance and production review remain
required. Origin-bound inspection is not physical power-loss certification.
