# R23-K-B integration plan
Frozen parent 8656a7c2f8109e74cb26fb8ea7b4954370be69b0; G status/recover is semantic baseline, K-A is native verification baseline.
Hypothesis: direct native status and recover preserve the committed pointer and stage integrity, remove only safe pending scratch on recover, and reduce interpreter startup overhead.
Acceptance: exact canonical output including absent state; no pointer write; shared status/exclusive recovery lock; refuse corrupt state/current without touching pending; match G for safe/unsafe scratch and stage metadata; real K-A SIGKILL checkpoints, shared/exclusive contention, unchanged J-C launch and external rollback. Retain raw paired measurements and negative results. No production/power-cut claims.
