# R23-K-C plan
Frozen parent b5648d26bd5329cc4a8db10a32bc13687f18771b. G rollback is the semantic baseline; K-A atomic publication and KB literal canonical parser are implementation baselines.
Hypothesis: native rollback can independently verify previous without requiring current to remain intact, enforce expected-generation CAS, and safely publish one canonical pointer with previous cleared.
Acceptance: exact result and refusal side effects against G, malformed/overflow generation, prior/current corruption, pending metadata, actual SIGKILL at publication checkpoints, retry via KB and G, concurrent activation/rollback/readers, unchanged J-C consumer, regression of KA/KB, reproducible artifacts and matched resource observations. No physical or production claims.
