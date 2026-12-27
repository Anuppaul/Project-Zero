# R28-AZ — Integrated sealed native resync supervision

17,349-byte direct literal Linux x86-64 static candidate. Embeds exact
R28-AX producer and R28-AY independent verifier; both executed only
from sealed anonymous memfds. Captures exact receipt, actual owned-child
wait status and sealed verifier input, captures exact verifier line
and own actual wait. Emits PZRSSUP1 bounded envelope. No caller-supplied
resync wait status, no external executable fallback.

30 groups: 20 native supervision, four actual private Xorg, six
installed native author. Actual sync/read faults, both child exec
denials, SIGKILL, cancellation, parent death, seals and pipe backpressure.
No physical or hosted acceptance promotion. [ABI](ABI.md).

Run ./r28az/verify.sh in private lab; --new-only skips frozen chain;
--require-external exits 3 after bounded verification.
