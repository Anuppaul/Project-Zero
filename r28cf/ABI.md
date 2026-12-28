# dbes-supervised-publish ABI

Static literal Linux x86-64 executable. Exact invocation:
    dbes-supervised-publish SELECTOR
No caller exit argument. Same seven fixed selectors as R28-CB. FD0 input, FD1/2 open (pipeline silent), FD3–5 frozen authority directory capabilities, FD6 caller-owned mode-0700 publication directory (non-O_PATH). It must be outside authority trees and owner-controlled, stable, local filesystem supporting CE semantics. Exact directory identity equal to any authority root is refused; descendant relationships are not resolved by the runner. FD7+ discarded.

Embeds byte-for-byte CB supervisor and CE publisher, sealed executable memfds (six seals, exact reread plus EOF), no external program path. Creates fixed .pz-supervised.capture, exclusive mode0600, named single-link regular file required by CB. Forks CB child with FD1 capture, exact selector and empty environment, parent-death signal. Direct wait4 yields actual raw terminal status, accepts only normal 0,10,11. Checks capture identity then unlinks and syncs directory before second fork, retaining unlinked regular FD as publisher input. CE child receives FD0 capture and FD3 destination, exact selector and status string derived from actual wait4, not caller. CE verifies and publishes receipt.pzrsup using its own exclusive .pz-receipt.stage. Both children have parent-death signal, and outer runner has 8-second monotonic observed deadline per phase plus bounded direct-child kill/reap attempts (400 x 5 ms sleeps). Setup/cleanup outside phase deadlines, not hard real-time or a full descendant containment guarantee.

Exit contract:
- 0/10/11: actual supervisor exit, only after CE returned 0; 10/11 are published failure/deadline receipts, not successful builds.
- 21–27: actual CE exit 1–7 plus 20 (see R28-CE ABI). In particular 26: rename committed but fsync durability uncertain; 27: stage cleanup uncertain. 24: collision.
- 30: invalid args/FD admission.
- 31: pre-capture setup failure.
- 32: preexisting capture name; no removal.
- 33: supervisor abnormal/unsupported exit, capture cleanup completed, no publisher launched.
- 34: capture identity, unlink, sync or post-unlink link-count uncertainty; no publisher launched.
- 35: supervisor watchdog/clock failure, direct child reaped and capture cleaned; no publisher launched.
- 36: publisher abnormal, timeout or unqualified exit; publication may already have committed, inspect destination.
- 37: supervisor internal wait/fork/reap uncertainty; may leave capture, inspect destination.

No arbitrary paths, no stdout/stderr protocol, no caller-supplied actual-exit assertion. Neither receipt hash nor local child observation proves external authenticity. Same-UID hostile mutation, crash/power-loss recovery, durable storage under hardware faults and unqualified descendants remain outside the current contract. Stale capture or stage is refused, not auto-scavenged.
