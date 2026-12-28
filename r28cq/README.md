# R28-CQ — Selected Xauthority empty-display compatibility

External-only corrective launcher for the frozen R28-BJ owner collector.
Owner reported Ubuntu 26.04 x86-64 / 4 KiB / local display preflight,
eight out of eight reviewed images sealed successfully, but authorization
failed with "wrong display record". A redacted second diagnostic showed
both MIT records selected for :0 had an empty display-number suffix.
The earlier independent observation reported one unique cookie value;
the current owner must still pass the unique-value check.

Generated private test authorities reproduce the exact empty-number
format via actual xauth nmerge/list, not guessed text. The corrected
parser admits explicit matching display-number records or empty-number
records already selected by the original bounded `xauth list DISPLAY`
query. All included MIT records must encode one unique normalized
16-byte value; explicit wrong display numbers, malformed fields,
oversized output, missing and ambiguous values remain refused. A
selected empty number is not proof of authentication: the unchanged
native program still independently performs the X11 handshake on the
connected local filesystem socket. Existing normal Xauthority selection,
owner witness, sealed images, packet schema, challenge and verification
contracts remain unchanged. No change to access policy, no alternative
credential sourcing, no cookie logging, no change to native binary bytes.

Run **only on the authorized target**, in the dedicated checkout:
```sh
python3 -B r28cq/owner_session_fix.py preflight
```

If still BLOCKED, stop. If READY_FOR_OWNER_RUN, it is only readiness,
not proof of server acceptance or physical witness. Follow
[R28-BJ owner instructions](../r28bj/OWNER.md), substituting
`python3 -B r28cq/owner_session_fix.py` for
`python3 -B r28bj/owner_session.py` for challenge, collect and verify.
The original reviewer tools and packet format are unchanged.
Do not attest physical witness for a VM or scripted session.

Fresh cloud verification: same-format real xauth selection, matching/
mixed/ambiguous/unrelated exact-display records, 11 malformed or wrong
output cases, six invalid display numbers, all eight native pins sealed,
missing-display wrapper preflight blocked. No actual target run after
this fix yet. No physical acceptance, production signing, or gate promotion.
Replay `./r28cq/verify.sh`; strict production exit 3.
