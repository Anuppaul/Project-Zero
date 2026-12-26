# R28-Q · Native flat delivery dispatcher ABI

Static Linux x86-64 SysV, literal-byte ELF. FD3: existing caller-owned private 0700 administrative parent, FD4: existing caller-owned private 0700 materialized release directory. FD0/1/2 open. FD3 and FD4 must be distinct and non-nested in either direction. Exactly one selector, no caller-selected paths/program. Close unrelated inherited descriptors. Release directory is checked via independent descriptor and nonblocking shared flock, with fixed 16-member inventory, exact modes, owner, single link, lengths and canonical pinned SHA-256. Directory identity and metadata rechecked before dispatch. Selected bytes reread and independently sealed; native executable RX memfd, archive non-executable sealed memfd replacing stdin for admit/stage. Other operations pass caller stdin to downstream unchanged, e.g. recovery guard.
 
| Selector | Result |
|---|---|
| verify | VERIFIED followed by exact delivery manifest SHA-256 and LF |
| manifest | Exact DELIVERY.json bytes |
| control-* | Exact R28-K deploy/recovery command and output |
| overlay-* | Exact R28-N deploy/recovery command and output |
| launch-* | Exact R28-P deploy/recovery command and output |

Each plane exposes exactly admit, stage, publish, inspect, sync-published, inventory, retain, restore. 26 selectors total. Retain/restore use originating 16-byte little-endian device/inode guard; inventory uses each originating magic. No cross-plane commit, rollback, automatic recovery/deletion or activation. Dispatcher preflight refusal: exit 1, no stdout/stderr. Downstream result is preserved. Fully materialized release directory must stay present even for recovery through this entrypoint; original independent native bootstraps remain usable via their own trusted identities. All release members are pinned and checked per call; only selected executable/archive bytes are sealed. No concurrent hostile same-UID claim or atomic whole-set snapshot; cooperative lock is a verification-stage lease, not an operation-wide release lease after exec. Upstream native lifecycle and runtime authority protocols unchanged.
